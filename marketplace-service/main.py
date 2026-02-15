import json
import os
from datetime import datetime
from typing import Optional, Union

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pika import BlockingConnection, ConnectionParameters
from pydantic import BaseModel, field_validator
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    create_engine,
    select,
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
RABBIT_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL must be set for marketplace-service")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

app = FastAPI(title="Marketplace Service", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, nullable=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="active")
    category = Column(String, nullable=True, default="other")
    image_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    orders = relationship("Order", back_populates="product")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    buyer_id = Column(Integer, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    total_price = Column(Float, nullable=False)
    status = Column(String, nullable=False, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="orders")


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


def publish_event(event: dict):
    try:
        conn = BlockingConnection(ConnectionParameters(host=RABBIT_HOST))
        ch = conn.channel()
        ch.queue_declare(queue="market_events", durable=True)
        ch.basic_publish(exchange="", routing_key="market_events", body=json.dumps(event))
        conn.close()
    except Exception as e:
        print("Rabbit publish failed:", e)


class OrderReq(BaseModel):
    product_id: Union[int, str]  # Accept both int and string, will convert
    quantity: int = 1

    @field_validator('product_id')
    @classmethod
    def convert_product_id(cls, v):
        """Convert string product_id to int"""
        if isinstance(v, str):
            try:
                return int(v)
            except ValueError:
                raise ValueError("product_id must be a valid integer")
        return v


class ProductReq(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    stock: int = 1
    category: Optional[str] = "other"
    image_url: Optional[str] = None


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/products")
def get_products(db: Session = Depends(get_db)):
    """Get all products"""
    products = db.query(Product).filter(Product.status == "active").order_by(Product.created_at.desc()).all()
    return {
        "products": [
            {
                "id": str(p.id),  # Convert to string for frontend
                "name": p.name,
                "description": p.description or "",
                "price": p.price,
                "stock": p.stock,
                "status": p.status,
                "category": p.category or "other",
                "image_url": p.image_url or "",
                "seller_id": str(p.vendor_id) if p.vendor_id else "",
            }
            for p in products
        ]
    }


@app.post("/product")
def create_product(p: ProductReq, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new product"""
    product = Product(
        vendor_id=user_id,
        name=p.name,
        description=p.description,
        price=p.price,
        stock=p.stock,
        category=p.category or "other",
        image_url=p.image_url,
        status="active",
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return {
        "id": str(product.id),
        "name": product.name,
        "description": product.description or "",
        "price": product.price,
        "stock": product.stock,
        "status": product.status,
        "category": product.category or "other",
        "image_url": product.image_url or "",
        "seller_id": str(product.vendor_id) if product.vendor_id else "",
    }


@app.post("/order")
def create_order(o: OrderReq, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new order using Saga pattern with compensation.
    
    Saga Steps:
    1. Create pending order
    2. Reserve stock (reduce quantity)
    3. Confirm order
    
    Compensation: If any step fails, cancel order and restore stock.
    """
    product_id = int(o.product_id)
    
    # Lock product row to prevent race conditions
    product = db.execute(
        select(Product).where(Product.id == product_id).with_for_update()
    ).scalar_one_or_none()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if product.status != "active":
        raise HTTPException(status_code=400, detail="Product is not available")

    # Step 1: Create pending order (Saga step 1)
    order = Order(
        product_id=product.id,
        buyer_id=user_id,
        quantity=o.quantity,
        total_price=float(product.price) * o.quantity,
        status="pending",
    )
    db.add(order)
    db.flush()  # Get order ID without committing

    try:
        # Step 2: Reserve stock - reduce quantity (Saga step 2)
        if product.stock < o.quantity:
            # Compensation: Cancel order
            order.status = "cancelled"
            db.commit()
            publish_event({
                "type": "ORDER_CANCELLED",
                "order_id": order.id,
                "user": user_id,
                "reason": "insufficient_stock"
            })
            raise HTTPException(status_code=409, detail=f"Insufficient stock. Available: {product.stock}, Requested: {o.quantity}")

        # Reduce stock quantity
        product.stock -= o.quantity
        
        # Step 3: Confirm order (Saga step 3)
        order.status = "confirmed"
        db.commit()

        # Publish success event
        publish_event({
            "type": "ORDER_CONFIRMED",
            "order_id": order.id,
            "user": user_id,
            "product_id": product.id,
            "quantity": o.quantity
        })

        return {
            "order_id": order.id,
            "status": "confirmed",
            "total_price": order.total_price,
            "remaining_stock": product.stock,
        }
        
    except HTTPException:
        # Re-raise HTTP exceptions (already handled)
        db.rollback()
        raise
    except IntegrityError as e:
        # Compensation: Cancel order on database error
        db.rollback()
        order.status = "cancelled"
        db.add(order)
        db.commit()
        publish_event({
            "type": "ORDER_CANCELLED",
            "order_id": order.id,
            "user": user_id,
            "reason": "database_error"
        })
        raise HTTPException(status_code=409, detail="Order creation failed due to conflict") from e
    except Exception as e:
        # Compensation: Cancel order on any other error
        db.rollback()
        # Try to save cancelled order
        try:
            order.status = "cancelled"
            db.add(order)
            db.commit()
            publish_event({
                "type": "ORDER_CANCELLED",
                "order_id": order.id,
                "user": user_id,
                "reason": "system_error"
            })
        except:
            pass  # If order save fails, at least we tried
        raise HTTPException(status_code=500, detail=f"Order creation failed: {str(e)}")


@app.delete("/orders/{order_id}")
def cancel_order(
    order_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel an order and restore stock quantity (Saga compensation)."""
    # Lock order and product for update
    order = db.execute(
        select(Order).where(Order.id == order_id).with_for_update()
    ).scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Users can only cancel their own orders
    if order.buyer_id != user_id:
        raise HTTPException(
            status_code=403,
            detail="You can only cancel your own orders"
        )
    
    # Can only cancel confirmed orders
    if order.status != "confirmed":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel order with status '{order.status}'"
        )
    
    # Lock product for update
    product = db.execute(
        select(Product).where(Product.id == order.product_id).with_for_update()
    ).scalar_one_or_none()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    try:
        # Compensation: Restore stock quantity
        product.stock += order.quantity
        
        # Update order status
        order.status = "cancelled"
        db.commit()
        
        # Publish cancellation event
        publish_event({
            "type": "ORDER_CANCELLED",
            "order_id": order.id,
            "user": user_id,
            "reason": "user_cancellation",
            "stock_restored": order.quantity
        })
        
        return {
            "message": "Order cancelled successfully",
            "order_id": order.id,
            "stock_restored": order.quantity,
            "new_stock": product.stock
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Order cancellation failed: {str(e)}")


@app.get("/orders")
def get_orders(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all orders for the current user"""
    orders = (
        db.query(Order)
        .join(Product)
        .filter(Order.buyer_id == user_id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return {
        "orders": [
            {
                "id": str(o.id),
                "product_id": str(o.product_id),
                "status": o.status,
                "quantity": o.quantity,
                "total_price": o.total_price,
                "created_at": o.created_at.isoformat() if o.created_at else None,
                "products": {
                    "id": str(o.product.id) if o.product else "",
                    "name": o.product.name if o.product else "Unknown Product",
                    "description": o.product.description or "",
                    "price": o.product.price if o.product else 0,
                    "category": o.product.category or "other" if o.product else "other",
                } if o.product else None,
            }
            for o in orders
        ]
    }
