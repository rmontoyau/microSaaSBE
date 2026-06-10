from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    name: str
    email: EmailStr


class UserUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None


class UserResponse(BaseModel):
    id: int
    uuid: str
    name: str
    email: str
    status: str
    is_system_user: bool
    activation_token: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserPaginatedResponse(BaseModel):
    rows: list[UserResponse]
    page: int
    page_size: int
    total_pages: int
    total_rows: int

class UserAuth(BaseModel):
    user_id: int
    tenant_id: int
    role_id: int
    permissions: list[str]

    model_config = ConfigDict(from_attributes=True)