from app.services.tenant_service import TenantService
from app.schemas.user_schema import UserCreate
from app.schemas.tenant_schema import TenantWithOwnerCreate, TenantCreate
tenant_service = TenantService()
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

if __name__ == "__main__":
    create_tenant_with_owner()