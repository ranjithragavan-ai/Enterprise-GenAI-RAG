from pydantic import BaseModel
from typing import List, Optional

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    role: Optional[str] = None
    message: Optional[str] = None

class ChatRequest(BaseModel):
    message: str

class ChatMessage(BaseModel):
    sender: str
    text: str

class ChatHistoryResponse(BaseModel):
    success: bool
    history: List[ChatMessage]

class ChatResponse(BaseModel):
    success: bool
    response: str

class PdfCountResponse(BaseModel):
    success: bool
    count: int
    message: Optional[str] = None

class UploadResponse(BaseModel):
    success: bool
    message: str
    files: Optional[List[str]] = None

from datetime import date

class ContractBase(BaseModel):
    contract_name: str
    contract_type: str
    workflow: str
    contract_status: str
    participant: str
    start_date: date
    end_date: date

class ContractCreate(ContractBase):
    pass

class ContractResponse(ContractBase):
    id: int

    class Config:
        from_attributes = True

from datetime import datetime

class ChatLogResponse(BaseModel):
    id: int
    username: Optional[str] = None
    query: Optional[str] = None
    response: Optional[str] = None
    routed_to: Optional[str] = None
    trust_score: Optional[float] = None
    eval_feedback: Optional[str] = None
    trace_data: Optional[str] = None
    latency: Optional[float] = None
    timestamp: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class TelemetryResponse(BaseModel):
    total_count: int
    skip: int
    limit: int
    logs: List[ChatLogResponse]

