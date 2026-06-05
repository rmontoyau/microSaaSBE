from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RoleCreate(BaseModel):
    name: str


class RoleUpdate(BaseModel):
    name: str


class RoleResponse(BaseModel):
    id: int
    name: str
    display_name: str
    description: str | None
    is_system_role: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RolePaginatedResponse(BaseModel):
    rows: list[RoleResponse]
    page: int
    page_size: int
    total_pages: int
    total_rows: int


class AssignPermissionsRequest(BaseModel):
    role: str
    permissions: list[str]
