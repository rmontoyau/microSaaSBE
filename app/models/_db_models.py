from __future__ import annotations

from datetime import date, datetime
from enum import Enum as PyEnum

import sqlalchemy as sa
from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Enums — fuente única de verdad para todos los keys de string
# ---------------------------------------------------------------------------

class UserStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    BANNED = "banned"


class TenantStatus(int, PyEnum):
    ACTIVE = 1
    INACTIVE = 0
    SUSPENDED = 2


class DomainStatus(int, PyEnum):
    PENDING = 0
    VERIFIED = 1
    FAILED = 2


class InvitationStatus(int, PyEnum):
    PENDING = 0
    ACCEPTED = 1
    EXPIRED = 2
    CANCELLED = 3


class SubscriptionStatus(int, PyEnum):
    ACTIVE = 1
    CANCELLED = 2
    PAST_DUE = 3
    TRIALING = 4
    EXPIRED = 5


class PlanStatus(int, PyEnum):
    ACTIVE = 1
    INACTIVE = 0
    DEPRECATED = 2


class BillingCycle(str, PyEnum):
    MONTHLY = "monthly"
    YEARLY = "yearly"


class LimitPeriod(str, PyEnum):
    DAILY = "daily"
    MONTHLY = "monthly"
    FOREVER = "forever"


class ResourceKey(str, PyEnum):
    """
    Fuente única de verdad para los recursos medibles.
    Usar en PlanLimits.limit_key y TenantUsage.resource.
    """
    USERS = "users"
    API_REQUESTS_DAILY = "api_requests_daily"
    STORAGE_GB = "storage_gb"
    PROJECTS = "projects"
    DOMAINS = "domains"
    API_KEYS = "api_keys"


class TenantRoleType(str, PyEnum):
    """Roles dentro de un tenant. Independiente de los roles globales del sistema."""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class ApiKeyStatus(str, PyEnum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


# ---------------------------------------------------------------------------
# Mixin
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(
        Enum(UserStatus, name="user_status"),
        nullable=False,
        default=UserStatus.PENDING,
    )
    activation_token: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    auth_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    auth_provider_user_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_system_user: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relación a tenants via TenantUser (no secondary simple, ahora es modelo completo)
    tenant_memberships: Mapped[list[TenantUser]] = relationship(
        "TenantUser",
        back_populates="user",
    )

    # Roles globales del sistema (ej: superadmin)
    system_roles: Mapped[list[UserRole]] = relationship(
        "UserRole",
        back_populates="user",
    )


# ---------------------------------------------------------------------------
# Tenants
# ---------------------------------------------------------------------------

class Tenant(Base, TimestampMixin):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=TenantStatus.ACTIVE,
    )
    is_individual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    memberships: Mapped[list[TenantUser]] = relationship(
        "TenantUser",
        back_populates="tenant",
    )
    settings: Mapped[list[TenantSettings]] = relationship(
        "TenantSettings",
        back_populates="tenant",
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
    subscription: Mapped[Subscription | None] = relationship(
        "Subscription",
        back_populates="tenant",
        uselist=False,  # CORREGIDO: un tenant tiene una sola suscripción activa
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


# ---------------------------------------------------------------------------
# TenantUser — CAMBIO: de tabla simple a modelo completo con rol dentro del tenant
# ---------------------------------------------------------------------------

class TenantUser(Base, TimestampMixin):
    """
    Membresía de un usuario en un tenant.
    Reemplaza la tabla de unión simple tenant_users.
    Permite representar que un usuario es admin en tenant A y member en tenant B.
    """
    __tablename__ = "tenant_users"
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", name="uq_tenant_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum(TenantRoleType, name="tenant_role_type"),
        nullable=False,
        default=TenantRoleType.MEMBER,
    )
    # El owner es quien creó el tenant. Solo puede haber uno por tenant.
    # Se usa para notificaciones de límites y billing.
    is_owner: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    invited_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    joined_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="memberships")
    user: Mapped[User] = relationship("User", foreign_keys=[user_id], back_populates="tenant_memberships")
    invited_by: Mapped[User | None] = relationship("User", foreign_keys=[invited_by_user_id])


# ---------------------------------------------------------------------------
# TenantUsage — CAMBIO: agrega control de alertas para evitar spam
# ---------------------------------------------------------------------------

class TenantUsage(Base, TimestampMixin):
    __tablename__ = "tenant_usage"
    __table_args__ = (
        UniqueConstraint("tenant_id", "resource", "usage_date", name="uq_tenant_usage_resource_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    resource: Mapped[str] = mapped_column(
        Enum(ResourceKey, name="resource_key"),
        nullable=False,
    )
    usage_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    usage_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Control de alertas — evita enviar la misma alerta múltiples veces en el mismo período
    alerted_80_percent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    alerted_limit_reached_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="usage")


# ---------------------------------------------------------------------------
# TenantSettings
# ---------------------------------------------------------------------------

class TenantSettings(Base, TimestampMixin):
    __tablename__ = "tenant_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    key: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    is_encrypted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="settings")


# ---------------------------------------------------------------------------
# TenantApiKey
# ---------------------------------------------------------------------------

class TenantApiKey(Base, TimestampMixin):
    __tablename__ = "tenant_api_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain_id: Mapped[int | None] = mapped_column(ForeignKey("tenant_domains.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(50), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum(ApiKeyStatus, name="api_key_status"),
        nullable=False,
        default=ApiKeyStatus.ACTIVE,
    )
    scopes: Mapped[str] = mapped_column(String(255), nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="api_keys")
    domain: Mapped[TenantDomains | None] = relationship("TenantDomains")
    created_by_user: Mapped[User] = relationship("User")


# ---------------------------------------------------------------------------
# TenantDomains — CORREGIDO: is_primary duplicado removido
# ---------------------------------------------------------------------------

class TenantDomains(Base, TimestampMixin):
    __tablename__ = "tenant_domains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[int] = mapped_column(Integer, nullable=False, default=DomainStatus.PENDING)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)  # CORREGIDO: solo una vez
    verification_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="domains")


# ---------------------------------------------------------------------------
# TenantInvitation
# ---------------------------------------------------------------------------

class TenantInvitation(Base, TimestampMixin):
    __tablename__ = "tenant_invitations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum(TenantRoleType, name="tenant_role_type"),
        nullable=False,
        default=TenantRoleType.MEMBER,
    )
    token: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[int] = mapped_column(Integer, nullable=False, default=InvitationStatus.PENDING)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="invitations")


# ---------------------------------------------------------------------------
# TenantBranding
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# TenantContactInfo
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Subscription — CORREGIDO: uselist=False en Tenant, un tenant = una suscripción activa
# ---------------------------------------------------------------------------

class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False, unique=True)
    status: Mapped[int] = mapped_column(Integer, nullable=False, default=SubscriptionStatus.ACTIVE)
    billing_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    provider_subscription_id: Mapped[str] = mapped_column(String(255), nullable=False)
    trial_start_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    trial_end_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    current_period_start_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    current_period_end_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # Fecha en que el cliente solicitó cancelar. El acceso sigue hasta end_date.
    cancel_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="subscription")
    plan: Mapped[Plan] = relationship(
        "Plan",
        secondary="plan_subscriptions",
        back_populates="subscriptions",
        uselist=False,  # una suscripción tiene un plan activo
    )


# ---------------------------------------------------------------------------
# Roles y permisos (sistema global)
# ---------------------------------------------------------------------------

class Role(Base, TimestampMixin):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system_role: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    users: Mapped[list[UserRole]] = relationship("UserRole", back_populates="role")
    permissions: Mapped[list[Permission]] = relationship(
        "Permission",
        secondary="role_permissions",
        back_populates="roles",
    )


class UserRole(Base):
    """Roles globales del sistema para un usuario (ej: superadmin). No confundir con TenantUser.role."""
    __tablename__ = "user_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)

    user: Mapped[User] = relationship("User", back_populates="system_roles")
    role: Mapped[Role] = relationship("Role", back_populates="users")


class Permission(Base, TimestampMixin):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("modules.id"), nullable=False)

    roles: Mapped[list[Role]] = relationship(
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


# ---------------------------------------------------------------------------
# Planes y límites — CAMBIO: limit_key usa ResourceKey Enum
# ---------------------------------------------------------------------------

class Plan(Base, TimestampMixin):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[int] = mapped_column(Integer, nullable=False)  # en centavos
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USD")
    billing_cycle: Mapped[str] = mapped_column(
        Enum(BillingCycle, name="billing_cycle"),
        nullable=False,
    )
    status: Mapped[int] = mapped_column(Integer, nullable=False, default=PlanStatus.ACTIVE)

    subscriptions: Mapped[list[Subscription]] = relationship(
        "Subscription",
        secondary="plan_subscriptions",
        back_populates="plan",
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
    __table_args__ = (
        UniqueConstraint("plan_id", "limit_key", name="uq_plan_limit_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"), nullable=False)
    limit_key: Mapped[str] = mapped_column(
        Enum(ResourceKey, name="resource_key"),
        nullable=False,
    )
    limit_value: Mapped[int] = mapped_column(Integer, nullable=False)
    period: Mapped[str] = mapped_column(
        Enum(LimitPeriod, name="limit_period"),
        nullable=False,
    )

    plan: Mapped[Plan] = relationship("Plan", back_populates="limits")


# ---------------------------------------------------------------------------
# AuditLog
# ---------------------------------------------------------------------------

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    meta_data: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=sa.func.now())


# ---------------------------------------------------------------------------
# Modules
# ---------------------------------------------------------------------------

class Modules(Base, TimestampMixin):
    __tablename__ = "modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    permissions: Mapped[list[Permission]] = relationship("Permission", back_populates="module")
