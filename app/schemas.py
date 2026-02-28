from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class RequestCreate(BaseModel):
    clientName: str
    phone: str
    address: str
    problemText: str

class UserSchema(BaseModel):
    id: int
    username: str
    role: str
    class Config: from_attributes = True

class RequestSchema(BaseModel):
    id: int
    clientName: str
    phone: str
    address: str
    problemText: str
    status: str
    assignedTo: Optional[int]
    createdAt: datetime
    updatedAt: datetime
    class Config: from_attributes = True