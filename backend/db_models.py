from sqlalchemy import Column, Integer, String, Date
from database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False, default="user")

class Contract(Base):
    __tablename__ = "contracts"
    
    id = Column(Integer, primary_key=True, index=True)
    contract_name = Column(String, index=True)
    contract_type = Column(String)
    workflow = Column(String)
    contract_status = Column(String)
    participant = Column(String)
    start_date = Column(Date)
    end_date = Column(Date)

from sqlalchemy import Float, DateTime
from datetime import datetime

class ChatLog(Base):
    __tablename__ = "chat_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, index=True)
    query = Column(String)
    response = Column(String)
    routed_to = Column(String) # e.g., 'KNOWLEDGE', 'CONTRACTS', 'GENERAL'
    trust_score = Column(Float)
    eval_feedback = Column(String)
    trace_data = Column(String) # JSON payload of full trace
    latency = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)
