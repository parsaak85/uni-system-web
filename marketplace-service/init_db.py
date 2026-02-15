"""Initialize marketplace database with sample products"""
import os
import sys
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent directory to path to import models
sys.path.insert(0, os.path.dirname(__file__))

from main import Base, Product

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not set")
    sys.exit(1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def init_sample_data():
    """Seed database with sample products"""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if products already exist
        existing = db.query(Product).count()
        if existing > 0:
            print(f"Database already has {existing} products. Skipping seed.")
            return

        sample_products = [
            {
                "name": "Calculus I Textbook",
                "description": "Used textbook for Calculus I course. Good condition, minimal highlighting.",
                "price": 45.99,
                "stock": 3,
                "category": "textbooks",
                "status": "active",
            },
            {
                "name": "MacBook Pro 13\"",
                "description": "2020 MacBook Pro, 16GB RAM, 512GB SSD. Excellent condition.",
                "price": 899.99,
                "stock": 1,
                "category": "electronics",
                "status": "active",
            },
            {
                "name": "Notebook Set (5-pack)",
                "description": "College-ruled notebooks, perfect for taking notes.",
                "price": 12.50,
                "stock": 10,
                "category": "supplies",
                "status": "active",
            },
            {
                "name": "Scientific Calculator",
                "description": "TI-84 Plus graphing calculator. Used but fully functional.",
                "price": 75.00,
                "stock": 2,
                "category": "electronics",
                "status": "active",
            },
            {
                "name": "Organic Chemistry Textbook",
                "description": "Latest edition, like new condition. No markings.",
                "price": 120.00,
                "stock": 1,
                "category": "textbooks",
                "status": "active",
            },
        ]

        for prod_data in sample_products:
            product = Product(**prod_data, vendor_id=1, created_at=datetime.utcnow())
            db.add(product)

        db.commit()
        print(f"Successfully seeded {len(sample_products)} sample products!")
    except Exception as e:
        print(f"Error seeding data: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    init_sample_data()

