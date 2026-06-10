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
# Usuarios y Tenants
# ---------------------------------------------------------------------------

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
    role_id: Mapped[int | None] = mapped_column(ForeignKey("roles.id"), nullable=True)

    tenants: Mapped[list[Tenant]] = relationship(
        "Tenant",
        secondary="tenant_users",
        back_populates="users",
    )
    role: Mapped[Role | None] = relationship("Role")


class Tenant(Base, TimestampMixin):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str | None] = mapped_column(String(15), nullable=True)
    activation_token: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)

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
    domains: Mapped[list[TenantDomains]] = relationship(
        "TenantDomains",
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
    conversation_quota_bases: Mapped[list[ConversationQuotaBase]] = relationship(
        "ConversationQuotaBase",
        back_populates="tenant",
    )
    conversation_quota_packs: Mapped[list[ConversationQuotaPack]] = relationship(
        "ConversationQuotaPack",
        back_populates="tenant",
    )
    alert_recipients: Mapped[list[AlertRecipient]] = relationship(
        "AlertRecipient",
        back_populates="tenant",
    )


tenant_users = sa.Table(
    "tenant_users",
    Base.metadata,
    sa.Column("tenant_id", Integer, ForeignKey("tenants.id"), primary_key=True),
    sa.Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
)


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
    status: Mapped[str | None] = mapped_column(String(15), nullable=True)
    scopes: Mapped[str] = mapped_column(String(255), nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="api_keys")
    domain: Mapped[TenantDomains | None] = relationship("TenantDomains")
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
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar InvitationStatus enum
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="invitations")
    role: Mapped[Role] = relationship("Role")


# ---------------------------------------------------------------------------
# Dominios — entidad central de servicios
# ---------------------------------------------------------------------------

class TenantDomains(Base, TimestampMixin):
    __tablename__ = "tenant_domains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar DomainStatus enum
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verification_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="domains")

    # Servicios por dominio
    addons: Mapped[list[DomainAddon]] = relationship(
        "DomainAddon",
        back_populates="domain",
    )
    whatsapp_config: Mapped[DomainWhatsappConfig | None] = relationship(
        "DomainWhatsappConfig",
        back_populates="domain",
        uselist=False,
    )
    calendar_config: Mapped[DomainCalendarConfig | None] = relationship(
        "DomainCalendarConfig",
        back_populates="domain",
        uselist=False,
    )
    faq_documents: Mapped[list[DomainFaqDocument]] = relationship(
        "DomainFaqDocument",
        back_populates="domain",
    )
    product_catalog: Mapped[list[DomainProductCatalog]] = relationship(
        "DomainProductCatalog",
        back_populates="domain",
    )
    conversation_sessions: Mapped[list[ConversationSession]] = relationship(
        "ConversationSession",
        back_populates="domain",
    )
    conversation_quota_bases: Mapped[list[ConversationQuotaBase]] = relationship(
        "ConversationQuotaBase",
        back_populates="domain",
    )
    conversation_quota_packs: Mapped[list[ConversationQuotaPack]] = relationship(
        "ConversationQuotaPack",
        back_populates="domain",
    )


# ---------------------------------------------------------------------------
# Roles y Permisos
# ---------------------------------------------------------------------------

class Role(Base, TimestampMixin):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system_role: Mapped[bool] = mapped_column(Boolean, nullable=False)

    users: Mapped[list[User]] = relationship("User", back_populates="role")
    permissions: Mapped[list[Permission]] = relationship(
        "Permission",
        secondary="role_permissions",
        back_populates="roles",
    )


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

    permissions: Mapped[list[Permission]] = relationship(
        "Permission",
        back_populates="module",
    )


# ---------------------------------------------------------------------------
# Planes y Suscripciones
# ---------------------------------------------------------------------------

class Plan(Base, TimestampMixin):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    billing_cycle: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar BillingCycle enum
    tier: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar PlanStatus enum
    # Cantidad de conversaciones incluidas por período. Configurable en BD.
    # Al suscribirse se hace snapshot en Subscription.conversations_limit.
    conversations_limit: Mapped[int] = mapped_column(Integer, nullable=False)

    subscriptions: Mapped[list[Subscription]] = relationship(
        "Subscription",
        back_populates="plan",
    )


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)  # Usar SubscriptionStatus enum
    is_trial: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    cancel_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Snapshot del precio del plan al momento de la suscripción.
    price_snapshot: Mapped[float] = mapped_column(Float, nullable=False)
    # Snapshot de Plan.conversations_limit al momento de la suscripción.
    # Es el valor que se usa para crear ConversationQuotaBase en cada renovación.
    conversations_limit: Mapped[int] = mapped_column(Integer, nullable=False)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="subscriptions")
    plan: Mapped[Plan | None] = relationship("Plan", back_populates="subscriptions")
    conversation_quota_bases: Mapped[list[ConversationQuotaBase]] = relationship(
        "ConversationQuotaBase",
        back_populates="subscription",
    )


# ---------------------------------------------------------------------------
# Catálogos globales (administrados por el sistema)
# ---------------------------------------------------------------------------

class AddonCatalog(Base, TimestampMixin):
    __tablename__ = "addon_catalog"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Nombre interno del addon. Ej: "whatsapp", "product_catalog"
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar AddonStatus enum

    domain_addons: Mapped[list[DomainAddon]] = relationship(
        "DomainAddon",
        back_populates="addon_catalog",
    )


class ConversationPackCatalog(Base, TimestampMixin):
    __tablename__ = "conversation_pack_catalog"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Nombre descriptivo del paquete. Ej: "Paquete 500"
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar AddonStatus enum

    quota_packs: Mapped[list[ConversationQuotaPack]] = relationship(
        "ConversationQuotaPack",
        back_populates="pack_catalog",
    )


class SystemConfig(Base, TimestampMixin):
    __tablename__ = "system_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Clave única de configuración. Ej: "conversation_timeout_minutes",
    # "alert_threshold_1", "alert_threshold_2"
    key: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


# ---------------------------------------------------------------------------
# Addons por dominio
# ---------------------------------------------------------------------------

class DomainAddon(Base, TimestampMixin):
    __tablename__ = "domain_addons"
    __table_args__ = (
        # Un dominio no puede tener el mismo addon dos veces activo
        UniqueConstraint("domain_id", "addon_catalog_id", name="uq_domain_addon"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    addon_catalog_id: Mapped[int] = mapped_column(ForeignKey("addon_catalog.id"), nullable=False)
    # Snapshot del precio al momento de la contratación
    price_snapshot: Mapped[float] = mapped_column(Float, nullable=False)
    currency_snapshot: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # Usar DomainAddonStatus enum
    period_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="addons")
    addon_catalog: Mapped[AddonCatalog] = relationship("AddonCatalog", back_populates="domain_addons")


class DomainWhatsappConfig(Base, TimestampMixin):
    __tablename__ = "domain_whatsapp_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False, unique=True)
    # Único a nivel global — no puede repetirse entre dominios
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    waba_id: Mapped[str] = mapped_column(String(255), nullable=False)
    access_token_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    webhook_verify_token: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar WhatsappConfigStatus enum
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="whatsapp_config")


class DomainCalendarConfig(Base, TimestampMixin):
    __tablename__ = "domain_calendar_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False, unique=True)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar CalendarProvider enum
    account_email: Mapped[str] = mapped_column(String(255), nullable=False)
    access_token_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    token_expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # Horarios de trabajo en formato JSON. Estructura: días de la semana con
    # rangos de hora de inicio y fin. Ej: {"monday": {"start": "08:00", "end": "17:00"}}
    working_hours: Mapped[str] = mapped_column(Text, nullable=False)
    timezone: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar CalendarConfigStatus enum

    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="calendar_config")


# ---------------------------------------------------------------------------
# FAQ por dominio
# ---------------------------------------------------------------------------

class DomainFaqDocument(Base, TimestampMixin):
    __tablename__ = "domain_faq_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar FaqDocumentType enum
    # Referencia al archivo original en AWS S3
    s3_key: Mapped[str] = mapped_column(String(500), nullable=False)
    # Referencia al vector en la base de datos vectorial. Null si aún no fue procesado.
    vector_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar FaqDocumentStatus enum
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="faq_documents")
    uploaded_by: Mapped[User] = relationship("User")


# ---------------------------------------------------------------------------
# Catálogo de productos por dominio
# ---------------------------------------------------------------------------

class DomainProductCatalog(Base, TimestampMixin):
    __tablename__ = "domain_product_catalog"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Nullable — el producto puede no tener precio público
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar ProductStatus enum

    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="product_catalog")
    created_by: Mapped[User] = relationship("User")


# ---------------------------------------------------------------------------
# Conversaciones y Cuotas
# ---------------------------------------------------------------------------

class ConversationQuotaBase(Base, TimestampMixin):
    __tablename__ = "conversation_quota_base"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    subscription_id: Mapped[int] = mapped_column(ForeignKey("subscriptions.id"), nullable=False)
    # Snapshot de Subscription.conversations_limit al momento de crear la bolsa
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    period_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="conversation_quota_bases")
    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="conversation_quota_bases")
    subscription: Mapped[Subscription] = relationship("Subscription", back_populates="conversation_quota_bases")
    conversation_sessions: Mapped[list[ConversationSession]] = relationship(
        "ConversationSession",
        back_populates="quota_base",
    )


class ConversationQuotaPack(Base, TimestampMixin):
    __tablename__ = "conversation_quota_packs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    pack_catalog_id: Mapped[int] = mapped_column(ForeignKey("conversation_pack_catalog.id"), nullable=False)
    # Snapshot de cantidad y precio al momento de la compra o rollover
    quantity_snapshot: Mapped[int] = mapped_column(Integer, nullable=False)
    price_snapshot: Mapped[float] = mapped_column(Float, nullable=False)
    currency_snapshot: Mapped[str] = mapped_column(String(10), nullable=False)
    # Saldo actual disponible de este paquete
    balance: Mapped[int] = mapped_column(Integer, nullable=False)
    # Primer día del mes de origen. Usado para orden de consumo y regla de 6 meses.
    origin_period: Mapped[date] = mapped_column(Date, nullable=False)
    # True si este registro es producto de un rollover del período anterior
    is_rollover: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    purchased_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="conversation_quota_packs")
    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="conversation_quota_packs")
    pack_catalog: Mapped[ConversationPackCatalog] = relationship("ConversationPackCatalog", back_populates="quota_packs")
    conversation_sessions: Mapped[list[ConversationSession]] = relationship(
        "ConversationSession",
        back_populates="quota_pack",
    )


class ConversationSession(Base, TimestampMixin):
    __tablename__ = "conversation_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("tenant_domains.id"), nullable=False)
    # FK nullable a la fuente de la que se descontó la conversación
    quota_base_id: Mapped[int | None] = mapped_column(ForeignKey("conversation_quota_base.id"), nullable=True)
    quota_pack_id: Mapped[int | None] = mapped_column(ForeignKey("conversation_quota_packs.id"), nullable=True)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar ConversationChannel enum
    # Identificador externo del usuario en el canal.
    # Ej: número de teléfono en WhatsApp, session id en web.
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # Null mientras la conversación está activa
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # Usar ConversationStatus enum

    domain: Mapped[TenantDomains] = relationship("TenantDomains", back_populates="conversation_sessions")
    quota_base: Mapped[ConversationQuotaBase | None] = relationship(
        "ConversationQuotaBase",
        back_populates="conversation_sessions",
    )
    quota_pack: Mapped[ConversationQuotaPack | None] = relationship(
        "ConversationQuotaPack",
        back_populates="conversation_sessions",
    )


# ---------------------------------------------------------------------------
# Alertas de consumo
# ---------------------------------------------------------------------------

class AlertRecipient(Base, TimestampMixin):
    __tablename__ = "alert_recipients"
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", name="uq_alert_recipient"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    # Solo usuarios que pertenezcan al tenant. Validar en el service.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    tenant: Mapped[Tenant] = relationship("Tenant", back_populates="alert_recipients")
    user: Mapped[User] = relationship("User")


# ---------------------------------------------------------------------------
# Auditoría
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
# DEPRECADO — se mantiene por historial, no usar en código nuevo
# ---------------------------------------------------------------------------

class TenantUsage(Base, TimestampMixin):
    """
    DEPRECADO. Esta tabla queda obsoleta con la migración al modelo de servicios.
    El tracking de conversaciones se hace ahora mediante ConversationQuotaBase,
    ConversationQuotaPack y ConversationSession.
    No usar en código nuevo.
    """
    __tablename__ = "tenant_usage"
    __table_args__ = (
        UniqueConstraint("tenant_id", "resource", "usage_date", name="uq_tenant_usage_resource_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    resource: Mapped[str | None] = mapped_column(String(50), nullable=True)
    usage_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    usage_date: Mapped[date] = mapped_column(Date, nullable=False)
    alerted_80_percent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    alerted_limit_reached_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    tenant: Mapped[Tenant] = relationship("Tenant")


class PlanLimits(Base, TimestampMixin):
    """
    DEPRECADO. Esta tabla queda obsoleta con la migración al modelo de servicios.
    El único límite relevante ahora es conversaciones, gestionado mediante
    Plan.conversations_limit y Subscription.conversations_limit.
    No usar en código nuevo.
    """
    __tablename__ = "plan_limits"
    __table_args__ = (
        UniqueConstraint("plan_id", "limit_key", name="uq_plan_limit_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"), nullable=False)
    limit_key: Mapped[str] = mapped_column(String(50), nullable=False)
    limit_value: Mapped[int] = mapped_column(Integer, nullable=False)
    period: Mapped[str] = mapped_column(String(20), nullable=False)

    plan: Mapped[Plan] = relationship("Plan")