from __future__ import annotations

from datetime import date, datetime
import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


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


# ---------------------------------------------------------------------------
# USERS & TENANTS
# ---------------------------------------------------------------------------

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str | None] = mapped_column(String(15), nullable=True)  # UserStatus enum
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
    status: Mapped[str | None] = mapped_column(String(15), nullable=True)  # TenantStatus enum

    users: Mapped[list[User] | None] = relationship(
        "User",
        secondary="tenant_users",
        back_populates="tenants",
    )
    settings: Mapped[list[TenantSettings]] = relationship(
        "TenantSettings",
        back_populates="tenant",
    )
    api_keys: Mapped[list[TenantApiKey]] = relationship(
        "TenantApiKey",
        back_populates="tenant",
    )
    domains: Mapped[list[TenantDomain]] = relationship(
        "TenantDomain",
        back_populates="tenant",
    )
    subscriptions: Mapped[list[Subscription]] = relationship(
        "Subscription",
        back_populates="tenant",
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
    domain_conversation_packs: Mapped[list[DomainConversationPack]] = relationship(
        "DomainConversationPack",
        back_populates="tenant",
    )
    domain_usage: Mapped[list[DomainUsage]] = relationship(
        "DomainUsage",
        back_populates="tenant",
    )


tenant_users = sa.Table(
    "tenant_users",
    Base.metadata,
    sa.Column("tenant_id", Integer, ForeignKey("tenants.id"), primary_key=True),
    sa.Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
)


# ---------------------------------------------------------------------------
# TENANT SUPPORT TABLES (unchanged)
# ---------------------------------------------------------------------------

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
    status: Mapped[str | None] = mapped_column(String(15), nullable=True)  # ApiKeyStatus enum
    scopes: Mapped[str] = mapped_column(String(255), nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="api_keys")
    domain: Mapped[TenantDomain | None] = relationship("TenantDomain")
    created_by_user: Mapped[User] = relationship("User")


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


class TenantInvitation(Base, TimestampMixin):
    __tablename__ = "tenant_invitations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    token: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # InvitationStatus enum
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="invitations")
    role: Mapped[Role] = relationship("Role")


# ---------------------------------------------------------------------------
# ROLES & PERMISSIONS
# ---------------------------------------------------------------------------

class Role(Base, TimestampMixin):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system_role: Mapped[bool] = mapped_column(Boolean, nullable=False)

    users: Mapped[list[UserRole]] = relationship("UserRole", back_populates="role")
    permissions: Mapped[list[Permission]] = relationship(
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


class Modules(Base, TimestampMixin):
    __tablename__ = "modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    permissions: Mapped[list[Permission]] = relationship("Permission", back_populates="module")


# ---------------------------------------------------------------------------
# PLANS & SUBSCRIPTIONS
# ---------------------------------------------------------------------------

class Plan(Base, TimestampMixin):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Base price: includes 1 domain with default services
    price_base: Mapped[float] = mapped_column(Float, nullable=False)
    # Monthly cost charged per additional domain
    extra_domain_price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # PlanStatus enum

    subscriptions: Mapped[list[Subscription]] = relationship(
        "Subscription",
        back_populates="plan",
    )


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)  # SubscriptionStatus enum
    is_trial: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cancel_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="subscriptions")
    plan: Mapped[Plan | None] = relationship("Plan", back_populates="subscriptions")


# ---------------------------------------------------------------------------
# DOMAINS
# ---------------------------------------------------------------------------

class TenantDomain(Base, TimestampMixin):
    __tablename__ = "tenant_domains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)   # DomainStatus enum
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, default="UTC")
    verification_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="domains")
    channels: Mapped[list[DomainChannel]] = relationship(
        "DomainChannel",
        back_populates="domain",
    )
    services: Mapped[list[DomainService]] = relationship(
        "DomainService",
        back_populates="domain",
    )
    conversation_packs: Mapped[list[DomainConversationPack]] = relationship(
        "DomainConversationPack",
        back_populates="domain",
    )
    usage: Mapped[list[DomainUsage]] = relationship(
        "DomainUsage",
        back_populates="domain",
    )
    calendar_integration: Mapped[DomainCalendarIntegration | None] = relationship(
        "DomainCalendarIntegration",
        back_populates="domain",
        uselist=False,
    )
    faq_sources: Mapped[list[DomainFaqSource]] = relationship(
        "DomainFaqSource",
        back_populates="domain",
    )


# ---------------------------------------------------------------------------
# CHANNELS CATALOG & DOMAIN CHANNELS
# ---------------------------------------------------------------------------

class Channel(Base, TimestampMixin):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # ChannelType enum: web_chat | whatsapp
    key: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    conversations_limit_default: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # PlanStatus enum

    domain_channels: Mapped[list[DomainChannel]] = relationship(
        "DomainChannel",
        back_populates="channel",
    )


class DomainChannel(Base, TimestampMixin):
    __tablename__ = "domain_channels"
    __table_args__ = (
        UniqueConstraint("domain_id", "channel_id", name="uq_domain_channel"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id"), nullable=False)
    # Copied from channel.conversations_limit_default at activation; adjustable via packs
    conversations_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # DomainChannelStatus enum
    activated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    domain: Mapped[TenantDomain] = relationship("TenantDomain", back_populates="channels")
    channel: Mapped[Channel] = relationship("Channel", back_populates="domain_channels")
    usage: Mapped[list[DomainUsage]] = relationship(
        "DomainUsage",
        back_populates="domain_channel",
    )
    conversation_packs: Mapped[list[DomainConversationPack]] = relationship(
        "DomainConversationPack",
        back_populates="domain_channel",
    )


# ---------------------------------------------------------------------------
# SERVICES CATALOG & DOMAIN SERVICES
# ---------------------------------------------------------------------------

class Service(Base, TimestampMixin):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # ServiceKey enum: faq | appointments | products | live_handoff |
    #                  email_notifications | analytics
    key: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    # True = activated automatically when a domain is created (faq, appointments)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # PlanStatus enum

    domain_services: Mapped[list[DomainService]] = relationship(
        "DomainService",
        back_populates="service",
    )


class DomainService(Base, TimestampMixin):
    __tablename__ = "domain_services"
    __table_args__ = (
        UniqueConstraint("domain_id", "service_id", name="uq_domain_service"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # DomainChannelStatus enum
    activated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    domain: Mapped[TenantDomain] = relationship("TenantDomain", back_populates="services")
    service: Mapped[Service] = relationship("Service", back_populates="domain_services")


# ---------------------------------------------------------------------------
# CONVERSATION PACKS & USAGE
# ---------------------------------------------------------------------------

class DomainConversationPack(Base, TimestampMixin):
    __tablename__ = "domain_conversation_packs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    # Pack is scoped per channel (web_chat and whatsapp have separate limits)
    domain_channel_id: Mapped[int] = mapped_column(ForeignKey("domain_channels.id"), nullable=False)
    extra_conversations: Mapped[int] = mapped_column(Integer, nullable=False)
    price_at_purchase: Mapped[float] = mapped_column(Float, nullable=False)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # ConversationPackStatus enum

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="domain_conversation_packs")
    domain: Mapped[TenantDomain] = relationship("TenantDomain", back_populates="conversation_packs")
    domain_channel: Mapped[DomainChannel] = relationship(
        "DomainChannel",
        back_populates="conversation_packs",
    )


class DomainUsage(Base, TimestampMixin):
    __tablename__ = "domain_usage"
    __table_args__ = (
        UniqueConstraint(
            "domain_id", "domain_channel_id", "usage_month",
            name="uq_domain_usage_channel_month",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    domain_channel_id: Mapped[int] = mapped_column(ForeignKey("domain_channels.id"), nullable=False)
    conversations_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Always stored as the first day of the month (e.g. 2025-06-01)
    usage_month: Mapped[date] = mapped_column(Date, nullable=False)
    # Alert tracking: avoid re-sending the same alert within the same billing period
    alerted_80_percent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    alerted_limit_reached_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="domain_usage")
    domain: Mapped[TenantDomain] = relationship("TenantDomain", back_populates="usage")
    domain_channel: Mapped[DomainChannel] = relationship("DomainChannel", back_populates="usage")


# ---------------------------------------------------------------------------
# CALENDAR INTEGRATION (Google / Outlook — one per domain)
# ---------------------------------------------------------------------------

class DomainCalendarIntegration(Base, TimestampMixin):
    __tablename__ = "domain_calendar_integrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(
        ForeignKey("tenant_domains.id"), nullable=False, unique=True
    )
    # CalendarProvider enum: google | outlook
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    # Tokens are stored encrypted at the application layer
    access_token: Mapped[str] = mapped_column(String(2048), nullable=False)
    refresh_token: Mapped[str] = mapped_column(String(2048), nullable=False)
    token_expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # ID of the specific calendar inside Google/Outlook to read/write
    calendar_id: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # CalendarIntegrationStatus enum
    connected_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    domain: Mapped[TenantDomain] = relationship(
        "TenantDomain",
        back_populates="calendar_integration",
    )


# ---------------------------------------------------------------------------
# FAQ SOURCES (files and free text — multiple active per domain)
# ---------------------------------------------------------------------------

class DomainFaqSource(Base, TimestampMixin):
    __tablename__ = "domain_faq_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    # FaqSourceType enum: file | text
    source_type: Mapped[str] = mapped_column(String(10), nullable=False)
    # Populated when source_type = file
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Extracted text (from file pipeline) or content written directly by the client
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    # RAG pipeline state — RagStatus enum: pending | processing | indexed | failed
    rag_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    rag_indexed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Qdrant references — single global collection, points filtered by domain_id + faq_source_id
    qdrant_collection: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # JSON array of Qdrant point UUIDs inserted for this source; used for selective deletion
    qdrant_point_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # active | inactive

    domain: Mapped[TenantDomain] = relationship("TenantDomain", back_populates="faq_sources")


# ---------------------------------------------------------------------------
# AUDIT LOG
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
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=sa.func.now()
    )
