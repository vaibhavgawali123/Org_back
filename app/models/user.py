from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class UserModel(BaseModel):
    id: Optional[str] = None
    email: EmailStr
    hashed_password: str
    organization_id: str
    role: str = "admin"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
