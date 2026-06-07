from __future__ import annotations

from datetime import date, datetime
from enum import Enum 
import sqlalchemy as sa
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from .enums import (
    UserStatus,
    TenantStatus,
    ResourceKey,
    ApiKeyStatus,
)

class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=sa.func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=sa.func.now(),
        onupdate=sa.func.now(),
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str | None] = mapped_column(String(15), nullable=True)
    activation_token: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    auth_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    auth_provider_user_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_system_user: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_owner: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


    tenants: Mapped[list[Tenant]] = relationship(
        "Tenant",
        secondary="tenant_users",
        back_populates="users",
    )
    roles: Mapped[list[UserRole]] = relationship(
        "UserRole",
        back_populates="user",
    )


class Tenant(Base, TimestampMixin):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status:  Mapped[str | None] = mapped_column(String(15), nullable=True)
    is_individual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    users: Mapped[list[User]|None] = relationship(
        "User",
        secondary="tenant_users",
        back_populates="tenants",
    )
    settings: Mapped[list[TenantSettings]] = relationship(
        "TenantSettings",
        back_populates="tenant"
    )
    api_keys: Mapped[list[TenantApiKey]] = relationship(
        "TenantApiKey",
        back_populates="tenant",
    )
    domains: Mapped[list[TenantDomains]] = relationship(
        "TenantDomains",
        back_populates="tenant",
    )
    usage: Mapped[list[TenantUsage]] = relationship(
        "TenantUsage",
        back_populates="tenant",
    )
    subscription: Mapped[list[Subscription]] = relationship(
        "Subscription",
        back_populates="tenant"
    )
    branding: Mapped[TenantBranding | None] = relationship(
        "TenantBranding",
        back_populates="tenant",
        uselist=False,
    )
    contact_info: Mapped[TenantContactInfo | None] = relationship(
        "TenantContactInfo",
        back_populates="tenant",
        uselist=False,
    )
    invitations: Mapped[list[TenantInvitation]] = relationship(
        "TenantInvitation",
        back_populates="tenant",
    )

tenant_users = sa.Table(
    "tenant_users",
    Base.metadata,
    sa.Column("tenant_id", Integer, ForeignKey("tenants.id"), primary_key=True),
    sa.Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
)


class TenantUsage(Base, TimestampMixin):
    __tablename__ = "tenant_usage"
    __table_args__ = (
        UniqueConstraint("tenant_id", "resource", "usage_date", name="uq_tenant_usage_resource_date"),
    )
 
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    resource:  Mapped[str | None] = mapped_column(String(50), nullable=True)
    usage_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    usage_date: Mapped[date] = mapped_column(Date, nullable=False)
 
    # Control de alertas — evita enviar la misma alerta múltiples veces en el mismo período
    alerted_80_percent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    alerted_limit_reached_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
 
    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="usage")


class TenantSettings(Base, TimestampMixin):
    __tablename__ = "tenant_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    key: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    is_encrypted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="settings")


class TenantApiKey(Base, TimestampMixin):
    __tablename__ = "tenant_api_keys"
 
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain_id: Mapped[int | None] = mapped_column(ForeignKey("tenant_domains.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(50), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status:  Mapped[str | None] = mapped_column(String(15), nullable=True)
    scopes: Mapped[str] = mapped_column(String(255), nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
 
    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="api_keys")
    domain: Mapped[TenantDomains | None] = relationship("TenantDomains")
    created_by_user: Mapped[User] = relationship("User")


class TenantDomains(Base, TimestampMixin):
    __tablename__ = "tenant_domains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[int] = mapped_column(Integer, nullable=False)  # Usar TenantStates enum
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verification_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="domains")


class TenantInvitation(Base, TimestampMixin):
    __tablename__ = "tenant_invitations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    token: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[int] = mapped_column(Integer, nullable=False)  # Usar TenantStates enum
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="invitations")
    role: Mapped[Role] = relationship("Role")


class TenantBranding(Base, TimestampMixin):
    __tablename__ = "tenant_branding"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False, unique=True)
    logo_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    favicon_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    primary_color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    secondary_color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    custom_css_url: Mapped[str | None] = mapped_column(String(255), nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="branding")


class TenantContactInfo(Base, TimestampMixin):
    __tablename__ = "tenant_contact_info"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False, unique=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="contact_info")


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False, unique=True)
    status: Mapped[int] = mapped_column(Integer, nullable=False)  # Usar TenantStates enum
    billing_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    provider_subscription_id: Mapped[str] = mapped_column(String(255), nullable=False)
    trial_start_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    trial_end_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    current_period_start_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    current_period_end_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cancel_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="subscription")
    plans: Mapped[list[Plan]] = relationship(
        "Plan",
        secondary="plan_subscriptions",
        back_populates="subscriptions",
    )


class Role(Base, TimestampMixin):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system_role: Mapped[bool] = mapped_column(Boolean, nullable=False)

    users: Mapped[list[UserRole]] = relationship("UserRole", back_populates="role")
    permissions: Mapped[list["Permission"]] = relationship(
        "Permission",
        secondary="role_permissions",
        back_populates="roles",
    )


class UserRole(Base):
    __tablename__ = "user_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)

    user: Mapped[User] = relationship("User", back_populates="roles")
    role: Mapped[Role] = relationship("Role", back_populates="users")


class Permission(Base, TimestampMixin):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("modules.id"), nullable=False)
    roles: Mapped[list["Role"]] = relationship(
        "Role",
        secondary="role_permissions",
        back_populates="permissions",
    )
    module: Mapped[Modules] = relationship("Modules", back_populates="permissions")


role_permissions = sa.Table(
    "role_permissions",
    Base.metadata,
    sa.Column("role_id", Integer, ForeignKey("roles.id"), primary_key=True),
    sa.Column("permission_id", Integer, ForeignKey("permissions.id"), primary_key=True),
)

class Plan(Base, TimestampMixin):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    billing_cycle: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[int] = mapped_column(Integer, nullable=False)  # Usar TenantPlans enum

    subscriptions: Mapped[list[Subscription]] = relationship(
        "Subscription",
        secondary="plan_subscriptions",
        back_populates="plans",
    )
    limits: Mapped[list[PlanLimits]] = relationship("PlanLimits", back_populates="plan")

plan_subscriptions = sa.Table(
    "plan_subscriptions",
    Base.metadata,  
    sa.Column("plan_id", Integer, ForeignKey("plans.id"), primary_key=True),
    sa.Column("subscription_id", Integer, ForeignKey("subscriptions.id"), primary_key=True),
)



class PlanLimits(Base, TimestampMixin):
    __tablename__ = "plan_limits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"), nullable=False)
    resource: Mapped[str | None] = mapped_column(String(50), nullable=True)
    limit_key: Mapped[str] = mapped_column(String(50), nullable=False)
    limit_value: Mapped[int] = mapped_column(Integer, nullable=False)
    period: Mapped[str] = mapped_column(String(20), nullable=False)

    plan: Mapped[Plan] = relationship("Plan", back_populates="limits")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(Integer, nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    meta_data: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=sa.func.now())


class Modules(Base, TimestampMixin):
    __tablename__ = "modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    permissions: Mapped[list[Permission]] = relationship("Permission", back_populates="module")