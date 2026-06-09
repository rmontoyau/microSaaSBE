# API Reference

Este documento lista los endpoints disponibles bajo `/api/v1/` y muestra la estructura de datos que recibe y retorna cada uno.

## Convenciones generales

- Las respuestas exitosas usan el envoltorio estándar:

```json
{
  "data": {},
  "message": "success",
  "status": 200
}
```

- Los endpoints `DELETE` retornan `204 No Content` sin body.
- Los endpoints de tenant que operan sobre usuarios requieren el header `tenant_id`.
- Los listados y búsquedas usan `page` y `page_size` como query params opcionales.

## Health

### GET /api/v1/health/

Recibe:

- Sin body
- Sin query params
- Sin headers especiales

Retorna:

```json
{
  "status": "ok"
}
```

## Users de sistema

### POST /api/v1/user/

Recibe:

```json
{
  "name": "John Doe",
  "email": "john@example.com"
}
```

Retorna `201`:

```json
{
  "data": {
    "id": 1,
    "uuid": "c8d4c7b1-2a2d-4a68-8f8e-1e4b2d6f0a11",
    "name": "John Doe",
    "email": "john@example.com",
    "status": "pending",
    "is_system_user": true,
    "activation_token": "activation-token",
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 201
}
```

### GET /api/v1/user/

Recibe:

- Query params opcionales: `page`, `page_size`
- Ejemplo: `?page=1&page_size=20`

Retorna `200`:

```json
{
  "data": {
    "rows": [
      {
        "id": 1,
        "uuid": "c8d4c7b1-2a2d-4a68-8f8e-1e4b2d6f0a11",
        "name": "John Doe",
        "email": "john@example.com",
        "status": "pending",
        "is_system_user": true,
        "activation_token": "activation-token",
        "created_at": "2026-06-06T12:00:00Z",
        "updated_at": "2026-06-06T12:00:00Z"
      }
    ],
    "page": 1,
    "page_size": 20,
    "total_pages": 1,
    "total_rows": 1
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/user/search

Recibe:

- Query params requeridos: `q`
- Query params opcionales: `page`, `page_size`
- Ejemplo: `?q=john&page=1&page_size=20`

Retorna `200`:

```json
{
  "data": {
    "rows": [],
    "page": 1,
    "page_size": 20,
    "total_pages": 0,
    "total_rows": 0
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/user/{user_id}

Recibe:

- Path param: `user_id`

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "uuid": "c8d4c7b1-2a2d-4a68-8f8e-1e4b2d6f0a11",
    "name": "John Doe",
    "email": "john@example.com",
    "status": "pending",
    "is_system_user": true,
    "activation_token": "activation-token",
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 200
}
```

### PATCH /api/v1/user/{user_id}

Recibe:

```json
{
  "name": "John Updated",
  "email": "john.updated@example.com"
}
```

Los campos son opcionales; se actualizan solo los que vengan con valor.

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "uuid": "c8d4c7b1-2a2d-4a68-8f8e-1e4b2d6f0a11",
    "name": "John Updated",
    "email": "john.updated@example.com",
    "status": "pending",
    "is_system_user": true,
    "activation_token": "activation-token",
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:05:00Z"
  },
  "message": "success",
  "status": 200
}
```

## Tenants

### POST /api/v1/tenant/

Recibe:

```json
{
  "tenant": {
    "name": "Acme Corp",
    "email": "admin@acme.com"
  },
  "user": {
    "name": "Acme Owner",
    "email": "owner@acme.com"
  }
}
```

Retorna `201`:

```json
{
  "data": {
    "id": 1,
    "uuid": "f4a7db71-9fd5-47f3-bf7c-9b0f6f8d6f20",
    "name": "Acme Corp",
    "email": "admin@acme.com",
    "status": 0,
    "is_individual": true,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 201
}
```

### GET /api/v1/tenant/

Recibe:

- Query params opcionales: `page`, `page_size`

Retorna `200`:

```json
{
  "data": {
    "rows": [
      {
        "id": 1,
        "uuid": "f4a7db71-9fd5-47f3-bf7c-9b0f6f8d6f20",
        "name": "Acme Corp",
        "email": "admin@acme.com",
        "status": 0,
        "is_individual": true,
        "created_at": "2026-06-06T12:00:00Z",
        "updated_at": "2026-06-06T12:00:00Z"
      }
    ],
    "page": 1,
    "page_size": 20,
    "total_pages": 1,
    "total_rows": 1
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/tenant/search

Recibe:

- Query params requeridos: `q`
- Query params opcionales: `page`, `page_size`

Retorna `200`:

```json
{
  "data": {
    "rows": [],
    "page": 1,
    "page_size": 20,
    "total_pages": 0,
    "total_rows": 0
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/tenant/users

Recibe:

- Header requerido: `tenant_id`
- Query params opcionales: `page`, `page_size`

Retorna `200`:

```json
{
  "data": {
    "rows": [
      {
        "id": 1,
        "uuid": "c8d4c7b1-2a2d-4a68-8f8e-1e4b2d6f0a11",
        "name": "John Doe",
        "email": "john@example.com",
        "status": "pending",
        "is_system_user": false,
        "activation_token": "activation-token",
        "created_at": "2026-06-06T12:00:00Z",
        "updated_at": "2026-06-06T12:00:00Z"
      }
    ],
    "page": 1,
    "page_size": 20,
    "total_pages": 1,
    "total_rows": 1
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/tenant/users/search

Recibe:

- Header requerido: `tenant_id`
- Query params requeridos: `q`
- Query params opcionales: `page`, `page_size`

Retorna `200`:

```json
{
  "data": {
    "rows": [],
    "page": 1,
    "page_size": 20,
    "total_pages": 0,
    "total_rows": 0
  },
  "message": "success",
  "status": 200
}
```

### POST /api/v1/tenant/users

Recibe:

- Header requerido: `tenant_id`

```json
{
  "name": "Tenant User",
  "email": "tenant.user@example.com"
}
```

Retorna `201`:

```json
{
  "data": {
    "id": 1,
    "uuid": "f4a7db71-9fd5-47f3-bf7c-9b0f6f8d6f20",
    "name": "Acme Corp",
    "email": "admin@acme.com",
    "status": 0,
    "is_individual": true,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 201
}
```

### GET /api/v1/tenant/users/{user_id}

Recibe:

- Header requerido: `tenant_id`
- Path param: `user_id`

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "uuid": "c8d4c7b1-2a2d-4a68-8f8e-1e4b2d6f0a11",
    "name": "John Doe",
    "email": "john@example.com",
    "status": "pending",
    "is_system_user": false,
    "activation_token": "activation-token",
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 200
}
```

### PATCH /api/v1/tenant/users/{user_id}

Recibe:

- Header requerido: `tenant_id`

```json
{
  "name": "Tenant User Updated",
  "email": "tenant.updated@example.com"
}
```

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "uuid": "c8d4c7b1-2a2d-4a68-8f8e-1e4b2d6f0a11",
    "name": "Tenant User Updated",
    "email": "tenant.updated@example.com",
    "status": "pending",
    "is_system_user": false,
    "activation_token": "activation-token",
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:05:00Z"
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/tenant/{tenant_id}

Recibe:

- Path param: `tenant_id`

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "uuid": "f4a7db71-9fd5-47f3-bf7c-9b0f6f8d6f20",
    "name": "Acme Corp",
    "email": "admin@acme.com",
    "status": 0,
    "is_individual": true,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 200
}
```

### PATCH /api/v1/tenant/

Recibe:

- Header requerido: `tenant_id`

```json
{
  "name": "Acme Corp Updated",
  "email": "new-admin@acme.com",
  "is_individual": false
}
```

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "uuid": "f4a7db71-9fd5-47f3-bf7c-9b0f6f8d6f20",
    "name": "Acme Corp Updated",
    "email": "new-admin@acme.com",
    "status": 0,
    "is_individual": false,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:05:00Z"
  },
  "message": "success",
  "status": 200
}
```

## Roles

### POST /api/v1/roles/

Recibe:

```json
{
  "name": "admin"
}
```

Retorna `201`:

```json
{
  "data": {
    "id": 1,
    "name": "admin",
    "display_name": "Admin",
    "description": null,
    "is_system_role": false,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 201
}
```

### GET /api/v1/roles/

Recibe:

- Query params opcionales: `page`, `page_size`

Retorna `200`:

```json
{
  "data": {
    "rows": [
      {
        "id": 1,
        "name": "admin",
        "display_name": "Admin",
        "description": null,
        "is_system_role": false,
        "created_at": "2026-06-06T12:00:00Z",
        "updated_at": "2026-06-06T12:00:00Z"
      }
    ],
    "page": 1,
    "page_size": 20,
    "total_pages": 1,
    "total_rows": 1
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/roles/{role_id}

Recibe:

- Path param: `role_id`

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "name": "admin",
    "display_name": "Admin",
    "description": null,
    "is_system_role": false,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 200
}
```

### PUT /api/v1/roles/{role_id}

Recibe:

```json
{
  "name": "manager"
}
```

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "name": "manager",
    "display_name": "Manager",
    "description": null,
    "is_system_role": false,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:05:00Z"
  },
  "message": "success",
  "status": 200
}
```

### DELETE /api/v1/roles/{role_id}

Recibe:

- Path param: `role_id`

Retorna:

- `204 No Content`
- Sin body

### POST /api/v1/roles/assign_permissions

Recibe:

```json
{
  "role": "admin",
  "permissions": ["users_read", "users_write"]
}
```

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "name": "admin",
    "display_name": "Admin",
    "description": null,
    "is_system_role": false,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:05:00Z"
  },
  "message": "success",
  "status": 200
}
```

## Modules

### POST /api/v1/modules/

Recibe:

```json
{
  "display_name": "Billing"
}
```

Retorna `201`:

```json
{
  "data": {
    "id": 1,
    "name": "billing",
    "display_name": "Billing",
    "description": null,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 201
}
```

### GET /api/v1/modules/

Recibe:

- Query params opcionales: `page`, `page_size`

Retorna `200`:

```json
{
  "data": {
    "rows": [
      {
        "id": 1,
        "name": "billing",
        "display_name": "Billing",
        "description": null,
        "created_at": "2026-06-06T12:00:00Z",
        "updated_at": "2026-06-06T12:00:00Z"
      }
    ],
    "page": 1,
    "page_size": 20,
    "total_pages": 1,
    "total_rows": 1
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/modules/search

Recibe:

- Query params requeridos: `q`
- Query params opcionales: `page`, `page_size`

Retorna `200`:

```json
{
  "data": {
    "rows": [],
    "page": 1,
    "page_size": 20,
    "total_pages": 0,
    "total_rows": 0
  },
  "message": "success",
  "status": 200
}
```

### GET /api/v1/modules/{module_id}

Recibe:

- Path param: `module_id`

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "name": "billing",
    "display_name": "Billing",
    "description": null,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:00:00Z"
  },
  "message": "success",
  "status": 200
}
```

### PUT /api/v1/modules/{module_id}

Recibe:

```json
{
  "display_name": "Billing Pro"
}
```

Retorna `200`:

```json
{
  "data": {
    "id": 1,
    "name": "billing",
    "display_name": "Billing Pro",
    "description": null,
    "created_at": "2026-06-06T12:00:00Z",
    "updated_at": "2026-06-06T12:05:00Z"
  },
  "message": "success",
  "status": 200
}
```

### DELETE /api/v1/modules/{module_id}

Recibe:

- Path param: `module_id`

Retorna:

- `204 No Content`
- Sin body

## Plans

### POST /api/v1/plans/

Recibe:

```json
{
  "name": "Starter",
  "description": "Plan inicial para equipos pequeños",
  "price": 19.99,
  "currency": "USD",
  "billing_cycle": "monthly"
}
```

Reglas de validación:

- `name`: requerido, máximo 50 caracteres.
- `price`: requerido, debe ser mayor a 0.
- `currency`: requerido, máximo 10 caracteres.
- `billing_cycle`: requerido, valores permitidos `monthly` o `yearly`.

Retorna `201`:

```json
{
  "data": {
    "uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
    "name": "Starter",
    "description": "Plan inicial para equipos pequeños",
    "price": 19.99,
    "currency": "USD",
    "billing_cycle": "monthly",
    "status": "active",
    "limits": [],
    "created_at": "2026-06-07T10:00:00Z",
    "updated_at": "2026-06-07T10:00:00Z"
  },
  "message": "Plan created successfully",
  "status": 201
}
```

Errores comunes:

- `400 INVALID_BODY`: body ausente o no JSON.
- `400 VALIDATION_ERROR`: payload inválido por esquema Pydantic.
- `409 PLAN_NAME_ALREADY_EXISTS`: ya existe un plan con ese nombre.

### GET /api/v1/plans/

Recibe:

- Query param opcional: `include_all` (`true` o `false`, default `false`).

Comportamiento:

- Si `include_all=false`, retorna solo planes activos.
- Si `include_all=true`, retorna activos e inactivos.

Retorna `200`:

```json
{
  "data": [
    {
      "uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
      "name": "Starter",
      "description": "Plan inicial para equipos pequeños",
      "price": 19.99,
      "currency": "USD",
      "billing_cycle": "monthly",
      "status": "active",
      "limits": [
        {
          "limit_key": "users",
          "limit_value": 10,
          "limit_period": "forever"
        }
      ],
      "created_at": "2026-06-07T10:00:00Z",
      "updated_at": "2026-06-07T10:00:00Z"
    }
  ],
  "message": "Plans retrieved successfully",
  "status": 200
}
```

### GET /api/v1/plans/search

Recibe:

- Query param requerido: `q`.
- Query param opcional: `include_all` (`true` o `false`, default `false`).
- Ejemplo: `?q=starter&include_all=true`

Reglas de búsqueda:

- `q` no puede venir vacío.
- La búsqueda es parcial sobre `name` y `description`.

Retorna `200`:

```json
{
  "data": [
    {
      "uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
      "name": "Starter",
      "description": "Plan inicial para equipos pequeños",
      "price": 19.99,
      "currency": "USD",
      "billing_cycle": "monthly",
      "status": "active",
      "limits": [],
      "created_at": "2026-06-07T10:00:00Z",
      "updated_at": "2026-06-07T10:00:00Z"
    }
  ],
  "message": "Plans search completed successfully",
  "status": 200
}
```

Errores comunes:

- `400 INVALID_BODY`: cuando `q` no viene o está vacío.

### GET /api/v1/plans/{plan_uuid}

Recibe:

- Path param: `plan_uuid`.

Retorna `200`:

```json
{
  "data": {
    "uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
    "name": "Starter",
    "description": "Plan inicial para equipos pequeños",
    "price": 19.99,
    "currency": "USD",
    "billing_cycle": "monthly",
    "status": "active",
    "limits": [
      {
        "limit_key": "users",
        "limit_value": 10,
        "limit_period": "forever"
      }
    ],
    "created_at": "2026-06-07T10:00:00Z",
    "updated_at": "2026-06-07T10:00:00Z"
  },
  "message": "Plan retrieved successfully",
  "status": 200
}
```

Errores comunes:

- `404 PLAN_NOT_FOUND`: plan inexistente.

### PUT /api/v1/plans/{plan_uuid}

Recibe:

- Path param: `plan_uuid`.
- Body con cualquiera de los campos editables (todos opcionales):

```json
{
  "name": "Starter Plus",
  "description": "Plan con más capacidad",
  "price": 29.99,
  "currency": "USD",
  "billing_cycle": "yearly"
}
```

Reglas de validación:

- Si se envía `name`, máximo 50 caracteres.
- Si se envía `price`, debe ser mayor a 0.
- Si se envía `currency`, máximo 10 caracteres.
- Si se envía `billing_cycle`, debe ser `monthly` o `yearly`.

Retorna `200`:

```json
{
  "data": {
    "uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
    "name": "Starter Plus",
    "description": "Plan con más capacidad",
    "price": 29.99,
    "currency": "USD",
    "billing_cycle": "yearly",
    "status": "active",
    "limits": [],
    "created_at": "2026-06-07T10:00:00Z",
    "updated_at": "2026-06-07T10:05:00Z"
  },
  "message": "Plan updated successfully",
  "status": 200
}
```

Errores comunes:

- `400 INVALID_BODY`: body ausente o no JSON.
- `400 VALIDATION_ERROR`: payload inválido.
- `404 PLAN_NOT_FOUND`: plan inexistente.
- `409 PLAN_NAME_ALREADY_EXISTS`: el nombre nuevo ya existe.
- `422 PLAN_INACTIVE`: el plan está inactivo.

### DELETE /api/v1/plans/{plan_uuid}

Recibe:

- Path param: `plan_uuid`.

Comportamiento:

- Hace soft delete: cambia `status` a `inactive`.
- No elimina el registro físicamente.

Retorna `200`:

```json
{
  "data": {
    "uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
    "name": "Starter",
    "description": "Plan inicial para equipos pequeños",
    "price": 19.99,
    "currency": "USD",
    "billing_cycle": "monthly",
    "status": "inactive",
    "limits": [],
    "created_at": "2026-06-07T10:00:00Z",
    "updated_at": "2026-06-07T10:10:00Z"
  },
  "message": "Plan deactivated successfully",
  "status": 200
}
```

Errores comunes:

- `404 PLAN_NOT_FOUND`: plan inexistente.
- `422 PLAN_INACTIVE`: el plan ya estaba inactivo.

### POST /api/v1/plans/limits

Recibe:

```json
{
  "plan_uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
  "limits": [
    {
      "limit_key": "users",
      "limit_value": 10,
      "limit_period": "forever"
    },
    {
      "limit_key": "api_requests_daily",
      "limit_value": 50000,
      "limit_period": "daily"
    }
  ]
}
```

Reglas de validación:

- `limits` es requerido y debe traer al menos 1 elemento.
- `limit_value` debe ser mayor a 0.
- `limit_key` permitidos:
  - `users`
  - `api_requests_daily`
  - `storage_gb`
  - `projects`
  - `domains`
  - `api_keys`
- `limit_period` permitidos:
  - `daily`
  - `monthly`
  - `forever`

Comportamiento:

- Si un `limit_key` ya existe para el plan, se actualiza (upsert).
- Si se repite el mismo `limit_key` en el request, prevalece el último valor enviado.

Retorna `200`:

```json
{
  "data": {
    "uuid": "f7f2b9a3-26aa-4d49-90a5-a4de9e5f8f0e",
    "name": "Starter",
    "description": "Plan inicial para equipos pequeños",
    "price": 19.99,
    "currency": "USD",
    "billing_cycle": "monthly",
    "status": "active",
    "limits": [
      {
        "limit_key": "users",
        "limit_value": 10,
        "limit_period": "forever"
      },
      {
        "limit_key": "api_requests_daily",
        "limit_value": 50000,
        "limit_period": "daily"
      }
    ],
    "created_at": "2026-06-07T10:00:00Z",
    "updated_at": "2026-06-07T10:15:00Z"
  },
  "message": "Plan limits assigned successfully",
  "status": 200
}
```

Errores comunes:

- `400 INVALID_BODY`: body ausente o no JSON.
- `400 VALIDATION_ERROR`: payload inválido.
- `400 INVALID_LIMIT_KEY`: `limit_key` inválido.
- `400 INVALID_LIMIT_PERIOD`: `limit_period` inválido.
- `404 PLAN_NOT_FOUND`: plan inexistente.
- `422 PLAN_INACTIVE`: el plan está inactivo.

## Notas de estructura de respuesta

Los esquemas de salida utilizados por el API son:

- `UserResponse` y `UserPaginatedResponse`
- `TenantResponse` y `TenantPaginatedResponse`
- `RoleResponse` y `RolePaginatedResponse`
- `ModuleResponse` y `ModulePaginatedResponse`
- `PlanResponse`

En todos los casos paginados, `data` contiene:

```json
{
  "rows": [],
  "page": 1,
  "page_size": 20,
  "total_pages": 0,
  "total_rows": 0
}
```
