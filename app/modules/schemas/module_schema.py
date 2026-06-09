from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ModuleCreate(BaseModel):
    display_name: str
    description: str | None


class ModuleUpdate(BaseModel):
    display_name: str
    description: str | None
    


class ModuleResponse(BaseModel):
    id: int
    name: str
    display_name: str | None
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ModulePaginatedResponse(BaseModel):
    rows: list[ModuleResponse]
    page: int
    page_size: int
    total_pages: int
    total_rows: int
