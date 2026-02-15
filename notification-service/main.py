import json
import os
import threading
from datetime import datetime
from typing import Optional, Union

import pika
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import Boolean, Column, DateTime, Integer, String, create_engine, select
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET = os.getenv("JWT_SECRET", "supersecretjwt")
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "auth-service"
JWT_AUDIENCE = "smart-campus"
RABBIT_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL must be set for notification-service")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

app = FastAPI(title="Notification Service", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    type = Column(String, nullable=False, default="info")
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    source = Column(String, nullable=True)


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
        raise HTTPException(status_code=401, detail="Invalid token")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    return int(user_id)


class Msg(BaseModel):
    msg: str
    user_id: Optional[Union[int, str]] = None


@app.on_event("startup")
def on_startup():
    init_db()
    threading.Thread(target=rabbit_consumer, daemon=True).start()


@app.post("/notify")
def notify(m: Msg, db: Session = Depends(get_db)):
    """Create a notification via HTTP"""
    print("HTTP Notification received:", m.msg)

    if m.user_id is not None:
        # Handle both int and string user_id
        user_id = int(m.user_id) if isinstance(m.user_id, (str, int)) else m.user_id
        n = Notification(
            user_id=user_id,
            title="Notification",
            message=m.msg,
            type="info",
            source="learning",
        )
        db.add(n)
        db.commit()

    return {"ok": True}


@app.get("/notifications")
def get_notifications(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get notifications for a user"""
    rows = db.execute(
        select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc())
    ).scalars().all()
    return {
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "type": n.type,
                "read": n.read,
                "created_at": n.created_at,
                "source": n.source,
            }
            for n in rows
        ]
    }


def rabbit_consumer():
    """Consume events from RabbitMQ and create notifications"""
    try:
        conn = pika.BlockingConnection(pika.ConnectionParameters(host=RABBIT_HOST))
        ch = conn.channel()
        ch.queue_declare(queue="market_events", durable=True)

        def cb(ch, method, properties, body):
            try:
                ev = json.loads(body)
                print("Rabbit event:", ev)
                user = ev.get("user")
                if user is not None:
                    session = SessionLocal()
                    try:
                        title = "Order Update" if "ORDER" in ev.get("type", "") else "Notification"
                        message = f"Order {ev.get('type', 'updated')}: {ev.get('order_id', 'N/A')}"
                        n = Notification(
                            user_id=int(user),
                            title=title,
                            message=message,
                            type="success" if "CONFIRMED" in ev.get("type", "") else "warning",
                            source="market",
                        )
                        session.add(n)
                        session.commit()
                    except Exception as e:
                        print(f"Failed to create notification from event: {e}")
                    finally:
                        session.close()

                ch.basic_ack(delivery_tag=method.delivery_tag)
            except Exception as e:
                print(f"Error processing event: {e}")
                ch.basic_ack(delivery_tag=method.delivery_tag)

        ch.basic_consume(queue="market_events", on_message_callback=cb)
        ch.start_consuming()
    except Exception as e:
        print("Rabbit consumer error:", e)
