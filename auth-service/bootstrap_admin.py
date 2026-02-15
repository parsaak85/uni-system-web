"""
Bootstrap script to create the first admin user.
Run this script to create an admin account when setting up the system for the first time.

Usage:
    python bootstrap_admin.py --email admin@example.com --password YourPassword --name "Admin User"

Or run interactively:
    python bootstrap_admin.py
"""

import os
import sys
import argparse
from getpass import getpass

from dotenv import load_dotenv
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext

# Load environment variables
load_dotenv()


DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("Error: DATABASE_URL must be set in environment variables")
    sys.exit(1)

# Import the necessary models and functions
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, DateTime, Integer, String
from datetime import datetime

Base = declarative_base()

class UserModel(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default="student")
    created_at = Column(DateTime, default=datetime.utcnow)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash password with bcrypt, ensuring it doesn't exceed 72 bytes."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Password too long (maximum 72 bytes)")
    return pwd_context.hash(password)

def create_admin_user(email: str, password: str, full_name: str = None):
    """Create an admin user in the database."""
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if admin already exists
        existing = db.execute(select(UserModel).where(UserModel.email == email.lower())).scalar_one_or_none()
        if existing:
            print(f"User with email {email} already exists!")
            if existing.role == "admin":
                print(f"  This user is already an admin.")
            else:
                print(f"  Current role: {existing.role}")
                response = input(f"  Do you want to change this user to admin? (yes/no): ").strip().lower()
                if response == "yes":
                    existing.role = "admin"
                    db.commit()
                    print(f"✓ User {email} is now an admin!")
                else:
                    print("Operation cancelled.")
            return existing
        
        # Check if any admin exists
        admin_exists = db.execute(select(UserModel).where(UserModel.role == "admin")).scalar_one_or_none()
        if admin_exists:
            print("Warning: An admin user already exists in the system.")
            response = input("Do you still want to create another admin? (yes/no): ").strip().lower()
            if response != "yes":
                print("Operation cancelled.")
                return None
        
        # Create new admin user
        user = UserModel(
            email=email.lower(),
            full_name=full_name,
            password_hash=hash_password(password),
            role="admin",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"✓ Admin user created successfully!")
        print(f"  Email: {user.email}")
        print(f"  Name: {user.full_name or 'N/A'}")
        print(f"  Role: {user.role}")
        print(f"  ID: {user.id}")
        
        return user
    except Exception as e:
        db.rollback()
        print(f"Error creating admin user: {e}")
        sys.exit(1)
    finally:
        db.close()


def create_professor_user(email: str, password: str, full_name: str = None):
    """Create a professor user in the database."""
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if user already exists
        existing = db.execute(select(UserModel).where(UserModel.email == email.lower())).scalar_one_or_none()
        if existing:
            print(f"User with email {email} already exists!")
            if existing.role == "professor":
                print(f"  This user is already a professor.")
            else:
                print(f"  Current role: {existing.role}")
                response = input(f"  Do you want to change this user to professor? (yes/no): ").strip().lower()
                if response == "yes":
                    existing.role = "professor"
                    db.commit()
                    print(f"✓ User {email} is now a professor!")
                else:
                    print("Operation cancelled.")
            return existing
        
        # Create new professor user
        user = UserModel(
            email=email.lower(),
            full_name=full_name,
            password_hash=hash_password(password),
            role="professor",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"✓ Professor user created successfully!")
        print(f"  Email: {user.email}")
        print(f"  Name: {user.full_name or 'N/A'}")
        print(f"  Role: {user.role}")
        print(f"  ID: {user.id}")
        
        return user
    except Exception as e:
        db.rollback()
        print(f"Error creating professor user: {e}")
        sys.exit(1)
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="Bootstrap admin or professor user")
    parser.add_argument("--email", type=str, help="Email address")
    parser.add_argument("--password", type=str, help="Password (not recommended for security)")
    parser.add_argument("--name", type=str, help="Full name")
    parser.add_argument("--role", type=str, choices=["admin", "professor"], default="admin", help="Role to create")
    parser.add_argument("--interactive", action="store_true", help="Interactive mode")
    
    args = parser.parse_args()
    
    if args.interactive or not args.email:
        print("=" * 50)
        print("User Bootstrap Script")
        print("=" * 50)
        
        if not args.role:
            role = input("Role (admin/professor) [admin]: ").strip().lower() or "admin"
        else:
            role = args.role
        
        email = args.email or input(f"Enter {role} email: ").strip()
        if not email:
            print("Email is required!")
            sys.exit(1)
        
        password = args.password or getpass(f"Enter {role} password: ")
        if not password:
            print("Password is required!")
            sys.exit(1)
        
        if len(password) < 8:
            print("Warning: Password should be at least 8 characters long.")
            confirm = input("Continue anyway? (yes/no): ").strip().lower()
            if confirm != "yes":
                sys.exit(1)
        
        full_name = args.name or input(f"Enter full name (optional): ").strip() or None
    else:
        email = args.email
        password = args.password or getpass(f"Enter {args.role} password: ")
        if not password:
            print("Password is required!")
            sys.exit(1)
        full_name = args.name
        role = args.role
    
    if role == "admin":
        create_admin_user(email, password, full_name)
    elif role == "professor":
        create_professor_user(email, password, full_name)


if __name__ == "__main__":

    main()

