from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from auth import get_current_user
import db_models
from models import ContractCreate, ContractResponse

router = APIRouter()

@router.get("/contracts", response_model=List[ContractResponse])
def read_contracts(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    contracts = db.query(db_models.Contract).offset(skip).limit(limit).all()
    return contracts

@router.post("/contracts", response_model=ContractResponse)
def create_contract(contract: ContractCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_contract = db_models.Contract(**contract.model_dump())
    db.add(db_contract)
    db.commit()
    db.refresh(db_contract)
    return db_contract
