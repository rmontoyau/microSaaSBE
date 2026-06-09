from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RoleCreate(BaseModel):
    display_name: str
    description: str | None
    is_system_role: bool = False

class RoleSave(BaseModel):
    display_name: str
    description: str | None
    name: str

class RoleUpdate(BaseModel):
    display_name: str
    description: str | None


class RoleResponse(BaseModel):
    id: int
    display_name: str
    name: str
    description: str | None
    #is_system_role: bool
    #created_at: datetime
    #updated_at: datetime
    permissions: list[str] = []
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
