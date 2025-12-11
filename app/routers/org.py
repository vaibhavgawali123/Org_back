from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.schemas.org import CreateOrgRequest, OrgResponse, UpdateOrgRequest
from app.services.org_service import OrgService
from app.core.security import decode_token

router = APIRouter(prefix="/org", tags=["organization"])
service = OrgService()
auth_scheme = HTTPBearer(auto_error=False)

def get_current_context(credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload

@router.post("/create", response_model=OrgResponse)
async def create_org(body: CreateOrgRequest):
    try:
        data = await service.create_org(body.organization_name, body.email, body.password)
        return OrgResponse(**data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/get", response_model=OrgResponse)
async def get_org(organization_name: str = Query(..., description="Organization name")):
    data = await service.get_org(organization_name)
    if not data:
        raise HTTPException(status_code=404, detail="Organization not found")
    return OrgResponse(**data)

@router.put("/update", response_model=OrgResponse)
async def update_org(body: UpdateOrgRequest, ctx: dict = Depends(get_current_context)):
    try:
        data = await service.update_org(
            organization_name=body.organization_name,
            new_organization_name=body.new_organization_name,
            email=body.email,
            password=body.password,
            requester_org_id=ctx.get("organization_id"),
        )
        return OrgResponse(**data)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/delete")
async def delete_org(organization_name: str, ctx: dict = Depends(get_current_context)):
    try:
        ok = await service.delete_org(organization_name, requester_org_id=ctx.get("organization_id"))
        return {"success": ok}
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
