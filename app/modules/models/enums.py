from enum import Enum as PyEnum


class UserStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    BANNED = "banned"


class TenantStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class DomainStatus(str, PyEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"


class InvitationStatus(str, PyEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class SubscriptionStatus(str, PyEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    PAST_DUE = "past_due"
    TRIALING = "trialing"
    EXPIRED = "expired"


class PlanStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DEPRECATED = "deprecated"


class BillingCycle(str, PyEnum):
    MONTHLY = "monthly"
    YEARLY = "yearly"


class LimitPeriod(str, PyEnum):
    DAILY = "daily"
    MONTHLY = "monthly"
    FOREVER = "forever"


class ResourceKey(str, PyEnum):
    """
    DEPRECADO — ya no se usa en código nuevo.
    Se mantiene únicamente para no romper datos históricos en tenant_usage y plan_limits.
    No usar en modelos ni lógica nueva.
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


# --- Enums nuevos: migración a modelo de servicios ---

class AddonStatus(str, PyEnum):
    """Estado de un addon en el catálogo global."""
    ACTIVE = "active"
    INACTIVE = "inactive"


class DomainAddonStatus(str, PyEnum):
    """Estado de un addon contratado por un dominio."""
    ACTIVE = "active"
    PENDING_CANCELLATION = "pending_cancellation"


class WhatsappConfigStatus(str, PyEnum):
    """Estado de verificación de la configuración de WhatsApp de un dominio."""
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"


class CalendarProvider(str, PyEnum):
    """Proveedor de calendario soportado para el agente de citas."""
    GOOGLE = "google"
    OUTLOOK = "outlook"


class CalendarConfigStatus(str, PyEnum):
    """Estado de la conexión OAuth del calendario de un dominio."""
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


class FaqDocumentType(str, PyEnum):
    """Tipos de archivo soportados para documentos FAQ."""
    PDF = "pdf"
    DOC = "doc"
    HTML = "html"
    PLAIN_TEXT = "plain_text"


class FaqDocumentStatus(str, PyEnum):
    """Estado de procesamiento de un documento FAQ."""
    PENDING = "pending"
    PROCESSING = "processing"
    ACTIVE = "active"
    ERROR = "error"


class ProductStatus(str, PyEnum):
    """Estado de un producto en el catálogo del dominio."""
    ACTIVE = "active"
    INACTIVE = "inactive"


class ConversationChannel(str, PyEnum):
    """Canal por el que ocurre una conversación."""
    WEB = "web"
    WHATSAPP = "whatsapp"


class ConversationStatus(str, PyEnum):
    """Estado de una conversación."""
    ACTIVE = "active"
    ENDED = "ended"
    BLOCKED = "blocked"