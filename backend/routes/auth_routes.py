from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from models import LoginRequest, LoginResponse
from auth import verify_password, create_access_token
from database import get_db
import db_models

router = APIRouter()

@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest, db: Session = Depends(get_db)):
    # Query user from PostgreSQL
    user = db.query(db_models.User).filter(db_models.User.username == req.username).first()
    
    if user and verify_password(req.password, user.hashed_password):
        token = create_access_token(user.username, user.role)
        return LoginResponse(
            success=True,
            token=token,
            role=user.role
        )
    else:
        return LoginResponse(success=False, message="Invalid credentials")
