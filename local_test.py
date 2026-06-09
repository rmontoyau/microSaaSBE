from app.modules.services.tenant_service import TenantService
from app.modules.schemas.user_schema import UserCreate
from app.modules.schemas.tenant_schema import TenantWithOwnerCreate, TenantCreate
from app.modules.services.user_service import UserService

tenant_service = TenantService()
user_service = UserService()
def create_tenant_with_owner():
    body={
        "tenant": {
            "name": "Test Tenant",
            "email": "owner@testtenant.com"
        },
        "user": {
            "name": "Owner User",
            "email": "owneruser@email.com"
        }
    }
    
    data = TenantWithOwnerCreate(**body)
    tenant_response = tenant_service.create(data)
    print(tenant_response)


def auth_user(user_id: int):
    user = user_service.auth_user(user_id)
    if user:
        print(f"Authenticated user: {user.name} with roles {[role.name for role in user.roles]} and tenants {[tenant.name for tenant in user.tenants]}")
    else:
        print("User not found or authentication failed.")
if __name__ == "__main__":
    #create_tenant_with_owner()
    auth_user(1)

