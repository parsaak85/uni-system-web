import os
from datetime import datetime
from typing import Optional, List

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    create_engine,
    select,
    and_,
    func,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, relationship, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET = os.getenv("JWT_SECRET", "supersecretjwt")
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "auth-service"
JWT_AUDIENCE = "smart-campus"

if not DATABASE_URL:
    raise ValueError("DATABASE_URL must be set for booking-service")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

app = FastAPI(title="Booking Service", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    type = Column(String, nullable=True)
    capacity = Column(Integer, nullable=True)
    status = Column(String, nullable=False, default="active")
    created_at = Column(DateTime, default=datetime.utcnow)

    bookings = relationship("BookingModel", back_populates="resource")


class BookingModel(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(Integer, ForeignKey("resources.id"), nullable=False)
    user_id = Column(Integer, nullable=False)
    title = Column(String, nullable=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(String, nullable=False, default="confirmed")
    created_at = Column(DateTime, default=datetime.utcnow)

    resource = relationship("Resource", back_populates="bookings")


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
        )
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    return int(user_id)


class UserInfo:
    """Helper class to store user info from JWT"""
    def __init__(self, user_id: int, email: str, role: str):
        self.id = user_id
        self.email = email
        self.role = role


def get_current_user_with_role(credentials: HTTPAuthorizationCredentials = Depends(security)) -> UserInfo:
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    email = payload.get("email", "")
    role = payload.get("role", "student")
    
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    
    return UserInfo(user_id=int(user_id), email=email, role=role)


def require_professor(current_user: UserInfo = Depends(get_current_user_with_role)) -> UserInfo:
    """Dependency to check if user is professor or admin"""
    if current_user.role not in ["professor", "admin"]:
        raise HTTPException(
            status_code=403, 
            detail="Professor or admin access required"
        )
    return current_user


class Booking(BaseModel):
    room: str
    start: str  # ISO datetime
    end: str
    title: Optional[str] = "Booking"


class BookingOut(BaseModel):
    id: int
    room: str
    title: Optional[str]
    start_time: datetime
    end_time: datetime
    status: str

    class Config:
        orm_mode = True


class ResourceOut(BaseModel):
    id: int
    name: str
    type: Optional[str] = None
    capacity: Optional[int] = None
    status: str

    class Config:
        orm_mode = True


class RoomCreate(BaseModel):
    name: str
    type: Optional[str] = "room"
    capacity: Optional[int] = 10


@app.on_event("startup")
def on_startup():
    init_db()


@app.post("/book")
def book(b: Booking, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new booking with conflict checking and capacity management.
    
    Uses database locks to prevent simultaneous overbooking.
    Checks room capacity if applicable.
    """
    # Lock the resource row for update to prevent race conditions
    resource = db.execute(
        select(Resource).where(Resource.name == b.room).with_for_update()
    ).scalar_one_or_none()
    
    if not resource:
        raise HTTPException(status_code=404, detail=f"Room '{b.room}' not found")
    
    if resource.status != "active":
        raise HTTPException(status_code=400, detail="Room is not available for booking")

    start_time = datetime.fromisoformat(b.start.replace("Z", "+00:00"))
    end_time = datetime.fromisoformat(b.end.replace("Z", "+00:00"))

    if end_time <= start_time:
        raise HTTPException(status_code=400, detail="End time must be after start time")

    # Check for overlapping confirmed bookings with lock
    overlapping_bookings = db.execute(
        select(func.count(BookingModel.id)).where(
            and_(
                BookingModel.resource_id == resource.id,
                BookingModel.status == "confirmed",
                BookingModel.start_time < end_time,
                BookingModel.end_time > start_time,
            )
        )
    ).scalar() or 0

    if overlapping_bookings > 0:
        raise HTTPException(status_code=409, detail="Room already booked for this time slot")

    # Check capacity if room has capacity limit
    if resource.capacity is not None and resource.capacity > 0:
        # Count overlapping bookings (should be 0 from above check, but double-check)
        # This is for capacity-based rooms where multiple bookings can exist simultaneously
        # For now, we treat capacity as "max concurrent bookings"
        current_bookings_count = overlapping_bookings
        if current_bookings_count >= resource.capacity:
            raise HTTPException(
                status_code=409, 
                detail=f"Room at capacity ({resource.capacity} bookings)"
            )

    # Create booking within transaction (row lock ensures no race condition)
    booking = BookingModel(
        resource_id=resource.id,
        user_id=user_id,
        title=b.title,
        start_time=start_time,
        end_time=end_time,
        status="confirmed",
    )
    db.add(booking)
    try:
        db.commit()
        db.refresh(booking)
    except IntegrityError as e:
        db.rollback()
        # Double-check in case of race condition
        conflicts = db.execute(
            select(BookingModel).where(
                and_(
                    BookingModel.resource_id == resource.id,
                    BookingModel.status == "confirmed",
                    BookingModel.start_time < end_time,
                    BookingModel.end_time > start_time,
                )
            )
        ).scalars().all()
        if conflicts:
            raise HTTPException(status_code=409, detail="Room already booked (conflict detected)") from e
        raise HTTPException(status_code=500, detail="Booking creation failed") from e

    return {"status": "success", "booking_id": booking.id}


@app.delete("/bookings/{booking_id}")
def cancel_booking(
    booking_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel a booking. Users can only cancel their own bookings."""
    booking = db.execute(
        select(BookingModel).where(BookingModel.id == booking_id).with_for_update()
    ).scalar_one_or_none()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Users can only cancel their own bookings
    if booking.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail="You can only cancel your own bookings"
        )
    
    # Can only cancel confirmed bookings
    if booking.status != "confirmed":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel booking with status '{booking.status}'"
        )
    
    # Check if booking is in the past
    if booking.start_time < datetime.utcnow():
        raise HTTPException(
            status_code=400,
            detail="Cannot cancel past bookings"
        )
    
    # Update booking status to cancelled
    booking.status = "cancelled"
    db.commit()
    
    return {"message": "Booking cancelled successfully", "booking_id": booking.id}


@app.get("/bookings", response_model=dict)
def get_bookings(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all bookings for the current user."""
    rows: List[BookingModel] = (
        db.query(BookingModel).join(Resource).filter(BookingModel.user_id == user_id).order_by(BookingModel.start_time.desc()).all()
    )
    data = [
        {
            "id": b.id,
            "room": b.resource.name if b.resource else "",
            "title": b.title,
            "start_time": b.start_time,
            "end_time": b.end_time,
            "status": b.status,
        }
        for b in rows
    ]
    return {"bookings": data}


@app.get("/rooms", response_model=dict)
def get_rooms(db: Session = Depends(get_db)):
    """Get all available resources/rooms."""
    resources = db.query(Resource).order_by(Resource.name.asc()).all()
    return {
        "rooms": [
            {
                "id": r.id,
                "name": r.name,
                "type": r.type,
                "capacity": r.capacity,
                "status": r.status,
            }
            for r in resources
        ]
    }


@app.post("/rooms")
def create_room(
    room: RoomCreate,
    user: UserInfo = Depends(require_professor),
    db: Session = Depends(get_db)
):
    """Create a new room (professors and admins only)"""
    # Check if room with same name already exists
    existing = db.execute(select(Resource).where(Resource.name == room.name)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail=f"Room '{room.name}' already exists")
    
    resource = Resource(
        name=room.name,
        type=room.type or "room",
        capacity=room.capacity or 10,
        status="active",
    )
    db.add(resource)
    try:
        db.commit()
        db.refresh(resource)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Room name must be unique")
    
    return {
        "id": resource.id,
        "name": resource.name,
        "type": resource.type,
        "capacity": resource.capacity,
        "status": resource.status,
    }


@app.delete("/rooms/{room_id}")
def delete_room(
    room_id: int,
    user: UserInfo = Depends(require_professor),
    db: Session = Depends(get_db)
):
    """Delete a room (professors and admins only)"""
    resource = db.execute(select(Resource).where(Resource.id == room_id)).scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Check if room has active bookings
    active_bookings = db.execute(
        select(BookingModel).where(
            and_(
                BookingModel.resource_id == room_id,
                BookingModel.status == "confirmed",
                BookingModel.start_time >= datetime.utcnow()
            )
        )
    ).scalars().all()
    
    if active_bookings:
        raise HTTPException(
            status_code=400, 
            detail="Cannot delete room with active future bookings"
        )
    
    db.delete(resource)
    db.commit()
    return {"message": "Room deleted successfully"}
