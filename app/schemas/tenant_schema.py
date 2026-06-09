from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class TenantCreate(BaseModel):
    name: str
    email: EmailStr


class TenantOwnerCreate(BaseModel):
    name: str
    email: EmailStr


class TenantWithOwnerCreate(BaseModel):
    tenant: TenantCreate
    user: TenantOwnerCreate

class TenantActivationRequest(BaseModel):
    token: str
    tenant_uuid: str

class TenantUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None


class TenantResponse(BaseModel):
    id: int
    uuid: str
    name: str
    email: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TenantPaginatedResponse(BaseModel):
    rows: list[TenantResponse]
    page: int
    page_size: int
    total_pages: int
    total_rows: int
