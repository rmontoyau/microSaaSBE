from enum import Enum as PyEnum
class UserStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    BANNED = "banned"
 
 
class TenantStatus(str, PyEnum):
    ACTIVE = "active"
    PENDING = "pending"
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
    MINUTELY = "minutely"
    FOREVER = "forever"


class ResourceKey(str, PyEnum):
    """
    Single source of truth for measurable resources.
    Use in PlanLimits.limit_key and TenantUsage.resource.
    """
    USERS = "users"
    API_REQUESTS_DAILY = "api_requests_daily"
    REQUESTS_PER_MINUTE = "requests_per_minute"
    TRIAL_DAYS = "trial_days"    
    STORAGE_GB = "storage_gb"
    PROJECTS = "projects"
    DOMAINS = "domains"
    API_KEYS = "api_keys"
    #
    CHAT_BOTS = "chat_bots"
    WHATSAPP_BOTS = "whatsapp_bots"
    EMAILS_SENT_DAILY = "emails_sent_daily"
    SMS_SENT_DAILY = "sms_sent_daily"

 
 
class TenantRoleType(str, PyEnum):
    """Roles within a tenant, independent of global system roles."""
    TENANT_OWNER = "tenant_owner"
    TENANT_ADMIN = "tenant_admin"
    TENANT_USER = "tenant_user"
    TENANT_VIEWER = "tenant_viewer"
 
 
class ApiKeyStatus(str, PyEnum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


class PlanTier(str, PyEnum):
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"

class Roles(str, PyEnum):
    SUPER_ADMIN = "super_admin"
    SUPERVISOR = "supervisor"
    TENANT_OWNER = "tenant_owner"
    TENANT_ADMIN = "tenant_admin"
    TENANT_USER = "tenant_user"
    TENANT_VIEWER = "tenant_viewer"