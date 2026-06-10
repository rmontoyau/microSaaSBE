import logging

from app.modules.exceptions.module_exceptions import ModuleAlreadyExistsException
from app.modules.exceptions.plan_exceptions import PlanNameAlreadyExistsException
from app.modules.exceptions.role_exceptions import RoleAlreadyExistsException, RoleNotFoundException
from app.modules.models.enums import BillingCycle, LimitPeriod, PlanTier, ResourceKey
from app.modules.schemas.module_schema import ModuleCreate
from app.modules.schemas.plan_schemas import AssignPlanLimitsRequest, PlanCreateRequest, PlanLimitItemSchema
from app.modules.schemas.role_schema import AssignPermissionsRequest, RoleCreate
from app.modules.services.module_service import ModuleService
from app.modules.services.plan_service import PlanService
from app.modules.services.role_service import RoleService

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

module_service = ModuleService()
role_service = RoleService()
plan_service = PlanService()


def seed_modules() -> None:
    modules = [
        ModuleCreate(display_name="System User", description=None),
        ModuleCreate(display_name="System Tenant", description=None),
        ModuleCreate(display_name="System Roles", description=None),
        ModuleCreate(display_name="System Modules", description=None),
        ModuleCreate(display_name="System Plans", description=None),
        ModuleCreate(display_name="Tenant", description=None),
        ModuleCreate(display_name="Tenant Users", description=None),
        ModuleCreate(display_name="Tenant Config", description=None),
        ModuleCreate(display_name="Tenant Settings", description=None),
        ModuleCreate(display_name="Tenant Billing", description=None),
        ModuleCreate(display_name="Tenant Domains", description=None),
    ]
    for data in modules:
        try:
            result = module_service.create(data)
            logger.info("[modules] Created: %s", result.display_name)
        except ModuleAlreadyExistsException:
            logger.info("[modules] Already exists, skipping: %s", data.display_name)


def seed_roles() -> None:
    roles = [
        RoleCreate(display_name="Super Admin", description="super administrador del sistema", is_system_role=True),
        RoleCreate(display_name="Supervisor", description="gestiona el sistema", is_system_role=True),
        RoleCreate(display_name="Tenant Owner", description="Usuario principal", is_system_role=False),
        RoleCreate(display_name="Tenant Admin", description="Role utilizado para gestionar un tenant", is_system_role=False),
        RoleCreate(display_name="Tenant User", description="usuario general del tenant", is_system_role=False),
        RoleCreate(display_name="Tenant Viewer", description="usuario general del tenant", is_system_role=False),
    ]
    for data in roles:
        try:
            result = role_service.create(data)
            logger.info("[roles] Created: %s", result.display_name)
        except RoleAlreadyExistsException:
            logger.info("[roles] Already exists, skipping: %s", data.display_name)


_ALL = ("read", "create", "update", "delete")


def _perms(module_name: str, *actions: str) -> list[str]:
    return [f"{module_name}.{action}" for action in actions]


_ROLE_PERMISSIONS: dict[str, list[str]] = {
    "super_admin": [
        perm
        for mod in (
            "system_user", "system_tenant", "system_roles", "system_modules",
            "system_plans", "tenant", "tenant_users", "tenant_config",
            "tenant_settings", "tenant_billing", "tenant_domains",
        )
        for perm in _perms(mod, *_ALL)
    ],
    "supervisor": [
        *_perms("system_user", "read"),
        *_perms("system_roles", "read", "update"),
        *_perms("system_modules", "read", "update"),
        *_perms("system_tenant", "read", "update"),
    ],
    "tenant_owner": [
        *_perms("tenant", *_ALL),
        *_perms("tenant_users", *_ALL),
        *_perms("tenant_config", *_ALL),
        *_perms("tenant_billing", *_ALL),
        *_perms("tenant_domains", *_ALL),
    ],
    "tenant_admin": [
        *_perms("tenant", "read", "update"),
        *_perms("tenant_users", "read", "update"),
        *_perms("tenant_config", "read", "update"),
        *_perms("tenant_billing", "read"),
        *_perms("tenant_domains", *_ALL),
    ],
    "tenant_user": [
        *_perms("tenant", "read"),
        *_perms("tenant_users", "read", "update"),
        *_perms("tenant_config", "read"),
        *_perms("tenant_billing", "read"),
        *_perms("tenant_domains", "read"),
    ],
    "tenant_viewer": [
        *_perms("tenant", "read"),
        *_perms("tenant_users", "read"),
        *_perms("tenant_config", "read"),
        *_perms("tenant_billing", "read"),
        *_perms("tenant_domains", "read"),
    ],
}


def seed_permissions() -> None:
    for role_name, permissions in _ROLE_PERMISSIONS.items():
        try:
            result = role_service.assign_permissions(
                AssignPermissionsRequest(role=role_name, permissions=permissions)
            )
            logger.info("[permissions] Assigned %d permissions to: %s", len(result.permissions), role_name)
        except RoleNotFoundException:
            logger.warning("[permissions] Role not found, skipping: %s", role_name)


# limit_key values not yet in ResourceKey enum (requests_per_minute, chat_bots, whatsapp_bots)
# and limit_period "minutely" not in LimitPeriod — those entries are excluded until the enums are extended.
PLANS: list[dict] = [
    {
        "plan": PlanCreateRequest(
            name="Trial",
            description="Plan inicial para probar el sistema",
            price=0.0,
            currency="USD",
            billing_cycle=BillingCycle.WEEKLY,
            tier=PlanTier.BASIC,
        ),
        "limits": [
            PlanLimitItemSchema(limit_key=ResourceKey.USERS, limit_value=1, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.DOMAINS, limit_value=1, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.API_REQUESTS_DAILY, limit_value=1000, limit_period=LimitPeriod.DAILY),
        ],
    },
    {
        "plan": PlanCreateRequest(
            name="Personal",
            description="Plan básico para pequeñas empresas",
            price=15.99,
            currency="USD",
            billing_cycle=BillingCycle.WEEKLY,
            tier=PlanTier.BASIC,
        ),
        "limits": [
            PlanLimitItemSchema(limit_key=ResourceKey.USERS, limit_value=1, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.DOMAINS, limit_value=1, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.API_REQUESTS_DAILY, limit_value=10000, limit_period=LimitPeriod.DAILY),
        ],
    },
    {
        "plan": PlanCreateRequest(
            name="Starter",
            description="Plan básico para pequeñas empresas",
            price=39.99,
            currency="USD",
            billing_cycle=BillingCycle.WEEKLY,
            tier=PlanTier.BASIC,
        ),
        "limits": [
            PlanLimitItemSchema(limit_key=ResourceKey.USERS, limit_value=5, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.DOMAINS, limit_value=2, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.API_REQUESTS_DAILY, limit_value=10000, limit_period=LimitPeriod.DAILY),
        ],
    },
    {
        "plan": PlanCreateRequest(
            name="Business",
            description="Plan básico para pequeñas empresas",
            price=59.99,
            currency="USD",
            billing_cycle=BillingCycle.WEEKLY,
            tier=PlanTier.PRO,
        ),
        "limits": [
            PlanLimitItemSchema(limit_key=ResourceKey.USERS, limit_value=10, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.DOMAINS, limit_value=5, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.API_REQUESTS_DAILY, limit_value=10000, limit_period=LimitPeriod.DAILY),
        ],
    },
    {
        "plan": PlanCreateRequest(
            name="Pro",
            description="Plan profesional para empresas en crecimiento",
            price=99.99,
            currency="USD",
            billing_cycle=BillingCycle.WEEKLY,
            tier=PlanTier.ENTERPRISE,
        ),
        "limits": [
            PlanLimitItemSchema(limit_key=ResourceKey.USERS, limit_value=20, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.DOMAINS, limit_value=10, limit_period=LimitPeriod.FOREVER),
            PlanLimitItemSchema(limit_key=ResourceKey.API_REQUESTS_DAILY, limit_value=10000, limit_period=LimitPeriod.DAILY),
        ],
    },
]


def seed_plans() -> None:
    for entry in PLANS:
        plan_data: PlanCreateRequest = entry["plan"]
        limits: list[PlanLimitItemSchema] = entry["limits"]
        try:
            plan = plan_service.create_plan(plan_data)
            logger.info("[plans] Created: %s (uuid=%s)", plan.name, plan.uuid)
            plan_service.assign_limits(AssignPlanLimitsRequest(plan_uuid=plan.uuid, limits=limits))
            logger.info("[plans] Limits assigned to: %s", plan.name)
        except PlanNameAlreadyExistsException:
            logger.info("[plans] Already exists, skipping: %s", plan_data.name)


if __name__ == "__main__":
    logger.info("=== Seeding modules ===")
    seed_modules()
    logger.info("=== Seeding roles ===")
    seed_roles()
    logger.info("=== Seeding permissions ===")
    seed_permissions()
    logger.info("=== Seeding plans ===")
    seed_plans()
    logger.info("=== Seed completed ===")
