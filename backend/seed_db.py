import os
from datetime import date
from database import engine, SessionLocal
import db_models
from auth import hash_password
from dotenv import load_dotenv

# Load env in case it wasn't
load_dotenv()

def seed_data():
    # Create tables if they don't exist
    db_models.Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    # --- Seed Users ---
    if db.query(db_models.User).count() == 0:
        print("Seeding database with initial users...")
        
        users = [
            {"username": "admin", "password": "password123", "role": "admin"},
            {"username": "user", "password": "password123", "role": "user"},
            {"username": "ragavan", "password": "ragavan", "role": "admin"},
        ]
        
        for u in users:
            db_user = db_models.User(
                username=u["username"],
                hashed_password=hash_password(u["password"]),
                role=u["role"]
            )
            db.add(db_user)
        
        db.commit()
        print("Users seeded successfully.")
    else:
        print("Users already exist in the database.")
    
    # --- Seed Contracts ---
    if db.query(db_models.Contract).count() == 0:
        print("Seeding database with initial contract data...")
        
        c1 = db_models.Contract(
            contract_name="Provider Agreement",
            contract_type="Vendor",
            workflow="Hierarchy (Level 1 -> Level 2)",
            contract_status="Pending Approval",
            participant="John Doe",
            start_date=date(2026, 7, 4),
            end_date=date(2026, 12, 31)
        )
        
        c2 = db_models.Contract(
            contract_name="Prayer Service Contract",
            contract_type="Service",
            workflow="Hierarchy (Level 1 -> HR/Legal)",
            contract_status="Active",
            participant="Jane Smith",
            start_date=date(2026, 7, 4),
            end_date=date(2026, 12, 31)
        )
        
        db.add(c1)
        db.add(c2)
        db.commit()
        print("Contracts seeded successfully.")
    else:
        print("Data already exists in the contracts table.")
        
    db.close()

if __name__ == "__main__":
    try:
        seed_data()
    except Exception as e:
        print(f"Error seeding database: {e}")
        print("Did you update the password in the .env file?")
