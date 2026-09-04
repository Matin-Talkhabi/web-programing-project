from pydantic import BaseModel
from typing import Optional, Union, Dict, Any
from uuid import UUID
from datetime import datetime
from .models import ExpenseStatus

class ExpenseBase(BaseModel):
    description: Optional[str] = None
    amount: float
    category: str

class ExpenseCreate(ExpenseBase):
    receipt_url: Optional[str] = None
    ocr_data: Optional[Dict[str, Any]] = None

class ExpenseUpdate(BaseModel):
    description: Optional[str] = None
    amount: Optional[float] = None
    category: Optional[str] = None
    status: Optional[ExpenseStatus] = None

class Expense(ExpenseBase):
    id: Union[UUID, str]
    employee_id: Union[UUID, str]
    receipt_url: Optional[str] = None
    upi_qr_url: Optional[str] = None
    ocr_data: Optional[Dict[str, Any]] = None
    status: ExpenseStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ExpenseStatusUpdate(BaseModel):
    status: ExpenseStatus


class SummaryRequest(BaseModel):
    user_id: str
    question: str  # Natural language question like "How much did I spend this month?"
    from_date: Optional[str] = None
    to_date: Optional[str] = None

class SummaryResponse(BaseModel):
    question: str
    answer: str  # Natural language response from LLM
    data: dict  # Supporting data (totals, categories, etc.)

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
    data: dict = {}  # Additional structured data if needed
