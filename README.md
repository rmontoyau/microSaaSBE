# microSaaSBE

Backend API for a multi-tenant micro-SaaS platform, built with Flask, SQLAlchemy, Pydantic, Alembic, and JWT-based authentication.

## Overview

This project provides a versioned REST API under `/api/v1` for:

- Tenant management
- System and tenant user management
- Role and permission management (RBAC)
- Module management (feature modules + auto-generated CRUD permissions)

The codebase follows a layered architecture:

- API controllers: request validation + HTTP responses
- Services: business logic and transaction boundaries
- Repositories: database access only
- Schemas: input/output models with Pydantic

## Tech Stack

- Python 3.12
- Flask
- SQLAlchemy ORM
- MySQL
- Pydantic v2
- Alembic (migrations)
- Pytest + pytest-mock
- JWT (Authorization: Bearer ...)
- dotenv

Main dependencies are declared in `requirements.txt`.

## Project Structure

```text
app/
  api/
    middleware/
    v1/
    error_handlers.py
    routes.py
  config/
    settings.py
  modules/
    exceptions/
    models/
    repositories/
    schemas/
    services/
  utils/

alembic/
tests/
seed_data.py
app.py
```

## How It Works

### 1. App bootstrap

The Flask app is created in `app.py`:

- Loads settings from environment variables
- Registers all API blueprints
- Registers global error handlers
- Applies authentication middleware to every request (`before_request`)

### 2. Authentication and authorization

- Public routes are whitelisted in middleware (health and tenant creation).
- All other routes require `Authorization: Bearer <token_or_user_id>`.
- If `LOCAL_TESTING=true`, the bearer token is treated as a user ID for local testing.
- On authenticated requests, user context is stored in `flask.g.user`.
- Authorization is enforced with the `@can("permission.name")` decorator.

### 3. RBAC model

- Roles have many permissions.
- Permissions follow the pattern `<module>.<action>`.
- Creating a module auto-creates 4 permissions:
  - `<module>.read`
  - `<module>.create`
  - `<module>.update`
  - `<module>.delete`

### 4. Layered flow

```mermaid
flowchart LR
    A[HTTP Request] --> B[Flask Controller]
    B --> C[Pydantic Validation]
    C --> D[Service Layer]
    D --> E[Repository Layer]
    E --> F[(MySQL)]
    F --> E --> D --> B --> G[JSON Response]
```

### 5. Standard success response

Most successful endpoints return:

```json
{
  "data": {},
  "message": "success",
  "status": 200
}
```

Delete operations return `204 No Content`.

### 6. Error handling

- Domain exceptions are converted to HTTP responses in global error handlers.
- Validation errors are mapped to `400 VALIDATION_ERROR`.
- Unhandled exceptions fall back to `500 INTERNAL_ERROR`.

## API Modules and Endpoints

Base prefix: `/api/v1`

### Health

- `GET /health/`

### Tenants

- `POST /tenant/` (public)
- `PUT /tenant/activate/<tenant_uuid>/<token>`
- `GET /tenant/`
- `GET /tenant/me`
- `PATCH /tenant/`
- `GET /tenant/search?q=...`

### Tenant Users

- `GET /tenant/users`
- `POST /tenant/users`
- `GET /tenant/users/<user_id>`
- `PATCH /tenant/users/<user_id>`
- `GET /tenant/users/search?q=...`

### System Users

- `POST /user/`
- `GET /user/`
- `GET /user/search?q=...`
- `GET /user/<user_id>`
- `PATCH /user/<user_id>`

### Roles

- `POST /roles/`
- `GET /roles/`
- `GET /roles/<role_id>`
- `PUT /roles/<role_id>`
- `DELETE /roles/<role_id>`
- `POST /roles/permissions`
- `GET /roles/permissions?q=...`

### Modules

- `POST /modules/`
- `GET /modules/`
- `GET /modules/search?q=...`
- `GET /modules/<module_id>`
- `PUT /modules/<module_id>`
- `DELETE /modules/<module_id>`

## Installation and Setup

## Option A: Local development (recommended)

### 1. Clone and enter project

```bash
git clone <your-repo-url>
cd microSaaSBE
```

### 2. Create and activate virtual environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Create `.env`

Create a `.env` file in the project root with at least:

```env
APP_NAME=micro-saas-be
ENVIRONMENT=dev
DEBUG=true
API_PREFIX=/api/v1

DB_HOST=localhost
DB_PORT=3306
DB_NAME=saas_local
DB_USER=saas_user
DB_PASSWORD=saas_pass

LOCAL_TESTING=true
```

You can alternatively set `DATABASE_URL`:

```env
DATABASE_URL=mysql+mysqlconnector://saas_user:saas_pass@localhost:3306/saas_local
```

### 5. Start MySQL

Using Makefile helper:

```bash
make mysql-create
```

If the container already exists:

```bash
make mysql-run
```

### 6. Run migrations

```bash
alembic upgrade head
```

### 7. (Optional) Seed initial data

```bash
python seed_data.py
```

### 8. Run API

```bash
python app.py
```

The API will be available at:

- `http://localhost:5000`

Route introspection endpoint:

- `GET /routes`

## Option B: Docker

The compose setup is now aligned with this Flask codebase.

### 1. Prepare env file

```bash
cp .env.example .env
```

### 2. Start containers

```bash
docker compose up --build
```

This starts:

- `api` on `http://localhost:5000`
- `db` (MySQL) on `localhost:3306`
- `redis` on `localhost:6379`
- `mailhog` UI on `http://localhost:8025`

The `api` container runs migrations automatically (`alembic upgrade head`) before starting `python app.py`.

### 3. Stop containers

```bash
docker compose down
```

## Testing

Run unit tests:

```bash
pytest
```

or:

```bash
make test
```

Current tests focus on:

- API behavior for users, tenants, roles, and modules
- Service-layer business logic
- Permission checks (`@can`)

## Migrations

Create migration:

```bash
alembic revision --autogenerate -m "your_message"
```

Apply migrations:

```bash
alembic upgrade head
```

Rollback one migration:

```bash
alembic downgrade -1
```

## Useful Make Commands

```bash
make help
make test
make mysql-create
make mysql-run
make mysql-stop
make docker-containers
make docker-volumes
make alembic-create message=create_users_table
make alembic-upgrade
make alembic-downgrade revision=-1
```

## Known Notes

- Route prefixes in code use singular `/user` and `/tenant`.
- Tests may register users with `/api/v1/users` while production routes are mounted as `/api/v1/user`.
- `PlanService` exists, but its referenced repositories are not present in `app/modules/repositories`.
- Some code paths still contain debug `print(...)` statements; consider replacing with structured logging.

## API Request Examples

For local testing mode (`LOCAL_TESTING=true`), use a numeric user ID as bearer token:

```bash
-H "Authorization: Bearer 1"
```

Create tenant with owner (public):

```bash
curl -X POST http://localhost:5000/api/v1/tenant/ \
  -H "Content-Type: application/json" \
  -d '{
    "tenant": {"name": "Acme", "email": "owner@acme.com"},
    "user": {"name": "Owner User", "email": "owner.user@acme.com"}
  }'
```

List modules (authenticated):

```bash
curl -X GET "http://localhost:5000/api/v1/modules/?page=1&page_size=20" \
  -H "Authorization: Bearer 1"
```

Create module:

```bash
curl -X POST http://localhost:5000/api/v1/modules/ \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "display_name": "System Billing",
    "description": "Billing administration"
  }'
```

Create role:

```bash
curl -X POST http://localhost:5000/api/v1/roles/ \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "display_name": "Support Agent",
    "description": "Can read tenant data",
    "is_system_role": true
  }'
```

Assign permissions to role:

```bash
curl -X POST http://localhost:5000/api/v1/roles/permissions \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "role": "support_agent",
    "permissions": [
      "system_tenant.read",
      "system_users.read",
      "system_modules.read"
    ]
  }'
```

Create system user:

```bash
curl -X POST http://localhost:5000/api/v1/user/ \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "System Operator",
    "email": "operator@example.com"
  }'
```

Search tenant users:

```bash
curl -X GET "http://localhost:5000/api/v1/tenant/users/search?q=owner&page=1&page_size=20" \
  -H "Authorization: Bearer 1"
```

## License

Add your license information here.
