from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime

class OrganizationModel(BaseModel):
    id: Optional[str] = None
    name: str
    collection_name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
