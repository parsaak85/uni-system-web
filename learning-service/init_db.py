"""Initialize learning database with sample exams"""
import os
import sys
from datetime import datetime, timedelta

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent directory to path to import models
sys.path.insert(0, os.path.dirname(__file__))

from main import Base, Exam

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL not set")
    sys.exit(1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def init_sample_data():
    """Seed database with sample exams"""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if exams already exist
        existing = db.query(Exam).count()
        if existing > 0:
            print(f"Database already has {existing} exams. Skipping seed.")
            return

        future_time = datetime.utcnow() + timedelta(days=7)

        sample_exams = [
            {
                "title": "Midterm Exam - Calculus I",
                "description": "Covers chapters 1-5: Limits, derivatives, and applications. Duration: 90 minutes.",
                "state": "active",
                "creator_id": 1,
                "professor_id": 1,
                "duration_minutes": 90,
                "start_time": future_time,
            },
            {
                "title": "Final Exam - Data Structures",
                "description": "Comprehensive exam covering all topics from the semester. Duration: 120 minutes.",
                "state": "active",
                "creator_id": 1,
                "professor_id": 1,
                "duration_minutes": 120,
                "start_time": future_time + timedelta(days=14),
            },
            {
                "title": "Quiz - Linear Algebra",
                "description": "Quick quiz on matrix operations and vector spaces. Duration: 30 minutes.",
                "state": "active",
                "creator_id": 1,
                "professor_id": 1,
                "duration_minutes": 30,
                "start_time": None,
            },
        ]

        for exam_data in sample_exams:
            exam = Exam(**exam_data, created_at=datetime.utcnow())
            db.add(exam)

        db.commit()
        print(f"Successfully seeded {len(sample_exams)} sample exams!")
    except Exception as e:
        print(f"Error seeding data: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    init_sample_data()
