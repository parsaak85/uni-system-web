"""Initialize booking database with sample rooms"""
import os
import sys
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent directory to path to import models
sys.path.insert(0, os.path.dirname(__file__))

from main import Base, Resource

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not set")
    sys.exit(1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def init_sample_data():
    """Seed database with sample rooms"""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if resources already exist
        existing = db.query(Resource).count()
        if existing > 0:
            print(f"Database already has {existing} rooms. Skipping seed.")
            return

        sample_rooms = [
            {"name": "Library Study Room A", "type": "study", "capacity": 4, "status": "active"},
            {"name": "Library Study Room B", "type": "study", "capacity": 6, "status": "active"},
            {"name": "Computer Lab 101", "type": "lab", "capacity": 20, "status": "active"},
            {"name": "Computer Lab 102", "type": "lab", "capacity": 25, "status": "active"},
            {"name": "Conference Room 1", "type": "conference", "capacity": 10, "status": "active"},
            {"name": "Conference Room 2", "type": "conference", "capacity": 15, "status": "active"},
            {"name": "Quiet Study Area", "type": "study", "capacity": 30, "status": "active"},
            {"name": "Group Project Room", "type": "project", "capacity": 8, "status": "active"},
        ]

        for room_data in sample_rooms:
            resource = Resource(**room_data, created_at=datetime.utcnow())
            db.add(resource)

        db.commit()
        print(f"Successfully seeded {len(sample_rooms)} sample rooms!")
    except Exception as e:
        print(f"Error seeding data: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    init_sample_data()

