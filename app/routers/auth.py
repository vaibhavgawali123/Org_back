from fastapi import APIRouter, HTTPException
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.org_service import OrgService
from app.core.security import create_access_token

router = APIRouter(prefix="/admin", tags=["auth"])
service = OrgService()

@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest):
    creds = await service.validate_admin_credentials(body.email, body.password)
    if not creds:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"admin_id": creds["admin_id"], "organization_id": creds["organization_id"]})
    return TokenResponse(access_token=token)
