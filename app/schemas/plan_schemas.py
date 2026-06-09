from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from ..models.enums import BillingCycle, LimitPeriod, ResourceKey, PlanTier


class PlanCreateRequest(BaseModel):
    name: str = Field(..., max_length=50)
    description: str | None = None
    price: float = Field(..., ge=0)
    currency: str = Field(..., max_length=10)
    billing_cycle: BillingCycle
    tier: PlanTier


class PlanUpdateRequest(BaseModel):
    name: str | None = Field(None, max_length=50)
    description: str | None = None
    price: float | None = Field(None, ge=0)
    currency: str | None = Field(None, max_length=10)
    billing_cycle: BillingCycle | None = None
    tier: PlanTier | None = None


class PlanLimitItemSchema(BaseModel):
    limit_key: ResourceKey
    limit_value: int = Field(..., gt=0)
    limit_period: LimitPeriod


class AssignPlanLimitsRequest(BaseModel):
    plan_uuid: str
    limits: list[PlanLimitItemSchema] = Field(..., min_length=1)


class PlanSearchRequest(BaseModel):
    q: str
    include_all: bool = False


class PlanLimitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    limit_key: str
    limit_value: int
    limit_period: str = Field(validation_alias="period")


class PlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    name: str
    description: str | None
    price: float
    currency: str
    billing_cycle: str
    tier: str
    status: str
    limits: list[PlanLimitResponse]
    created_at: datetime
    updated_at: datetime
