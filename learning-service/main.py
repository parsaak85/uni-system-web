import os
from datetime import datetime
from typing import Optional

import pybreaker
import requests
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, create_engine, select
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, relationship, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET = os.getenv("JWT_SECRET", "supersecretjwt")
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "auth-service"
JWT_AUDIENCE = "smart-campus"
NOTIF_URL = "http://notification:8005/notify"

if not DATABASE_URL:
    raise ValueError("DATABASE_URL must be set for learning-service")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

app = FastAPI(title="Learning Service", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

circuit = pybreaker.CircuitBreaker(fail_max=3, reset_timeout=10)


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    state = Column(String, nullable=False, default="draft")
    creator_id = Column(Integer, nullable=False)
    professor_id = Column(Integer, nullable=True)
    duration_minutes = Column(Integer, nullable=True, default=60)
    start_time = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    submissions = relationship("ExamSubmission", back_populates="exam")


class ExamSubmission(Base):
    __tablename__ = "exam_submissions"

    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    student_id = Column(Integer, nullable=False)
    answers_json = Column(Text, nullable=True)
    score = Column(Integer, nullable=True)
    status = Column(String, nullable=False, default="submitted")
    created_at = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime, nullable=True)

    exam = relationship("Exam", back_populates="submissions")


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


class UserInfo:
    """Helper class to store user info from JWT"""
    def __init__(self, user_id: int, email: str, role: str):
        self.id = user_id
        self.email = email
        self.role = role


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> UserInfo:
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    email = payload.get("email")
    role = payload.get("role", "student")
    
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    
    return UserInfo(user_id=int(user_id), email=email, role=role)


def require_professor(current_user: UserInfo = Depends(get_current_user)) -> UserInfo:
    """Dependency to check if user is professor or admin"""
    if current_user.role not in ["professor", "admin"]:
        raise HTTPException(
            status_code=403, 
            detail="Professor or admin access required"
        )
    return current_user


class ExamOut(BaseModel):
    id: int
    title: str
    description: str | None
    state: str

    class Config:
        orm_mode = True


class ExamReq(BaseModel):
    title: str
    description: Optional[str] = None
    duration_minutes: Optional[int] = 60
    start_time: Optional[str] = None


@app.on_event("startup")
def on_startup():
    init_db()


@app.post("/exams/{exam_id}/start")
def start_exam(
    exam_id: int,
    user: UserInfo = Depends(require_professor),
    db: Session = Depends(get_db)
):
    """Start an exam - change state from draft to active (professors and admins only)"""
    exam = db.execute(select(Exam).where(Exam.id == exam_id)).scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Check ownership (unless admin)
    if user.role != "admin" and exam.creator_id != user.id:
        raise HTTPException(
            status_code=403, 
            detail="You can only start your own exams"
        )
    
    # Update exam state to active
    exam.state = "active"
    if not exam.start_time:
        exam.start_time = datetime.utcnow()
    
    db.commit()
    db.refresh(exam)
    
    # Trigger notification via circuit breaker
    try:
        @circuit
        def call_notify():
            return requests.post(NOTIF_URL, json={"msg": f"Exam '{exam.title}' started", "user_id": str(user.id)})

        call_notify()
    except (pybreaker.CircuitBreakerError, Exception):
        # Continue even if notification fails
        pass
    
    return {
        "message": "Exam started successfully",
        "exam": {
            "id": str(exam.id),
            "title": exam.title,
            "status": exam.state,
            "start_time": exam.start_time.isoformat() if exam.start_time else None,
        }
    }


@app.post("/start-exam")
def start_exam_legacy(user: UserInfo = Depends(get_current_user)):
    """Legacy endpoint for starting exams - triggers notification via circuit breaker."""
    try:
        @circuit
        def call_notify():
            return requests.post(NOTIF_URL, json={"msg": "Exam started", "user_id": str(user.id)})

        r = call_notify()
        if r.status_code == 200:
            return {"status": "notified"}
        else:
            return {"status": "notification_failed", "code": r.status_code}
    except pybreaker.CircuitBreakerError:
        return {"status": "circuit_open"}
    except Exception as e:
        return {"status": "notify_error", "error": str(e)}


@app.post("/exams")
def create_exam(
    e: ExamReq, 
    user: UserInfo = Depends(require_professor), 
    db: Session = Depends(get_db)
):
    """Create a new exam (professors and admins only) - creates in draft state"""
    start_time = None
    if e.start_time:
        try:
            start_time = datetime.fromisoformat(e.start_time.replace("Z", "+00:00"))
        except:
            pass
    
    exam = Exam(
        title=e.title,
        description=e.description,
        creator_id=user.id,
        professor_id=user.id,
        duration_minutes=e.duration_minutes or 60,
        start_time=start_time,
        state="draft",  # Create in draft state, must be started manually
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return {
        "id": str(exam.id),
        "title": exam.title,
        "description": exam.description or "",
        "status": exam.state,
        "professor_id": str(exam.professor_id or exam.creator_id),
        "duration_minutes": exam.duration_minutes or 60,
        "start_time": exam.start_time.isoformat() if exam.start_time else None,
        "created_at": exam.created_at.isoformat() if exam.created_at else None,
    }


@app.get("/exams")
def get_exams(user: UserInfo = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all exams (all authenticated users can view)."""
    exams = db.execute(select(Exam).order_by(Exam.created_at.desc())).scalars().all()
    return {
        "exams": [
            {
                "id": str(e.id),
                "title": e.title,
                "description": e.description or "",
                "status": e.state,
                "professor_id": str(e.professor_id or e.creator_id),
                "duration_minutes": e.duration_minutes or 60,
                "start_time": e.start_time.isoformat() if e.start_time else None,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in exams
        ]
    }


@app.get("/exams/{exam_id}")
def get_exam(exam_id: int, user: UserInfo = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get a specific exam."""
    exam = db.execute(select(Exam).where(Exam.id == exam_id)).scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    return {
        "exam": {
            "id": str(exam.id),
            "title": exam.title,
            "description": exam.description or "",
            "status": exam.state,
            "professor_id": str(exam.professor_id or exam.creator_id),
            "duration_minutes": exam.duration_minutes or 60,
            "start_time": exam.start_time.isoformat() if exam.start_time else None,
            "created_at": exam.created_at.isoformat() if exam.created_at else None,
        }
    }


@app.delete("/exams/{exam_id}")
def delete_exam(
    exam_id: int, 
    user: UserInfo = Depends(require_professor), 
    db: Session = Depends(get_db)
):
    """Delete an exam (professors can only delete their own, admins can delete any)"""
    exam = db.execute(select(Exam).where(Exam.id == exam_id)).scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Check ownership (unless admin)
    if user.role != "admin" and exam.creator_id != user.id:
        raise HTTPException(
            status_code=403, 
            detail="You can only delete your own exams"
        )
    
    db.delete(exam)
    db.commit()
    return {"message": "Exam deleted successfully"}


@app.get("/submissions")
def get_submissions(user: UserInfo = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all exam submissions for the current user."""
    subs = (
        db.query(ExamSubmission)
        .join(Exam, Exam.id == ExamSubmission.exam_id)
        .filter(ExamSubmission.student_id == user.id)
        .order_by(ExamSubmission.created_at.desc())
        .all()
    )
    return {
        "submissions": [
            {
                "id": str(s.id),
                "exam_id": str(s.exam_id),
                "score": s.score,
                "status": s.status,
                "submitted_at": (s.created_at.isoformat() if s.created_at else None),
                "exams": {
                    "id": str(s.exam.id) if s.exam else "",
                    "title": s.exam.title if s.exam else "Unknown Exam",
                    "description": s.exam.description or "",
                    "status": s.exam.state if s.exam else "unknown",
                    "professor_id": str(s.exam.professor_id or s.exam.creator_id) if s.exam else "",
                    "duration_minutes": s.exam.duration_minutes or 60 if s.exam else 60,
                    "start_time": s.exam.start_time.isoformat() if s.exam and s.exam.start_time else None,
                } if s.exam else None,
            }
            for s in subs
        ]
    }