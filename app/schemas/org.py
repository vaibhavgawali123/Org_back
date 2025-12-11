from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class CreateOrgRequest(BaseModel):
    organization_name: str
    email: EmailStr
    password: str

class UpdateOrgRequest(BaseModel):
    organization_name: str
    new_organization_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

class OrgResponse(BaseModel):
    organization_name: str
    collection_name: str
    organization_id: str
