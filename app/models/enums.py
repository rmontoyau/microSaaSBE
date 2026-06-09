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
    WEEKLY = "weekly"
 
 
class LimitPeriod(str, PyEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    FOREVER = "forever"


class ResourceKey(str, PyEnum):
    """
    Fuente única de verdad para los recursos medibles.
    Usar en PlanLimits.limit_key y TenantUsage.resource.
    """
    USERS = "users"
    API_REQUESTS_DAILY = "api_requests_daily"
    TRIAL_DAYS = "trial_days"    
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
 
 
class PlanStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DEPRECATED = "deprecated"
