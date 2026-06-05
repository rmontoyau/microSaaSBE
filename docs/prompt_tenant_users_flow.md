# Prompt — Flujo Tenant & Users

> Lee el archivo `CLAUDE.md` antes de escribir cualquier línea de código.
> Todas las reglas de ese archivo son inmutables y tienen prioridad absoluta sobre este prompt.
> No tomes ninguna decisión de arquitectura, nomenclatura ni estructura que no esté aquí o en CLAUDE.md.

---

## Contexto

Los modelos SQLAlchemy ya existen en `app/models/db_models.py`. No los modifiques.
Los modelos relevantes para esta tarea son: `User`, `Tenant`, `tenant_users` (tabla asociativa).

Campos clave del modelo `User`:
- `id`, `uuid`, `name`, `email`, `status` (String NOT NULL), `is_system_user` (Boolean, default False)
- `activation_token` (String nullable unique), `auth_provider` (nullable), `auth_provider_id` (nullable)
- `last_login` (nullable)
- Relación many-to-many con `Tenant` via tabla `tenant_users`
- Relación con `UserRole`

Campos clave del modelo `Tenant`:
- `id`, `uuid`, `name` (unique), `email` (unique), `status` (Integer NOT NULL, default 0), `is_individual` (Boolean)
- Relaciones: `users`, `settings`, `api_keys`, `domains`, `usage`, `subscription`, `branding`, `contact_info`, `invitations`

---

## Archivos a crear

Crea exactamente estos archivos, en este orden, sin agregar ni omitir ninguno:

```
app/utils/utils.py
app/exceptions/tenant_exceptions.py
app/exceptions/user_exceptions.py
app/schemas/tenant_schema.py
app/schemas/user_schema.py
app/repositories/tenant_repository.py
app/repositories/user_repository.py
app/services/tenant_service.py
app/services/user_service.py
app/api/v1/tenant.py
app/api/v1/users.py
tests/unit/test_tenant_service.py
tests/unit/test_user_service.py
tests/unit/test_tenant_api.py
tests/unit/test_user_api.py
```

---

## 1. `app/utils/utils.py`

Crea dos funciones:

### `generate_uuid() -> str`
- Usa `uuid.uuid4()`.
- Retorna el UUID como string.
- Se usará para poblar el campo `uuid` de `User` y `Tenant` al momento de crearlos.

### `generate_activation_token(user_email: str, user_name: str) -> str`
- Genera un token único para activación de usuario.
- Combina `user_email` + `user_name` + un `uuid.uuid4()` como sal.
- Aplica `hashlib.sha256` sobre esa combinación.
- Retorna el hexdigest resultante (64 caracteres).
- Este token garantiza unicidad porque incluye un UUID aleatorio en cada llamada.

No agregues ninguna otra función. No importes librerías externas.

---

## 2. Excepciones custom

### `app/exceptions/tenant_exceptions.py`
```python
class TenantNotFoundException(Exception):
    pass

class TenantAlreadyExistsException(Exception):
    pass

class TenantCreationException(Exception):
    pass
```

### `app/exceptions/user_exceptions.py`
```python
class UserNotFoundException(Exception):
    pass

class UserAlreadyExistsException(Exception):
    pass

class UserCreationException(Exception):
    pass

class ForbiddenResourceException(Exception):
    pass
```

---

## 3. Schemas Pydantic — `app/schemas/`

### `app/schemas/tenant_schema.py`

```python
# Entrada para crear tenant
class TenantCreate(BaseModel):
    name: str
    email: EmailStr

# Entrada para crear usuario owner al momento de crear el tenant
class TenantOwnerCreate(BaseModel):
    name: str
    email: EmailStr

# Entrada completa del endpoint POST /api/v1/tenant
class TenantWithOwnerCreate(BaseModel):
    tenant: TenantCreate
    user: TenantOwnerCreate

# Entrada para editar tenant (PATCH — todos los campos opcionales)
class TenantUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    is_individual: bool | None = None

# Respuesta de tenant
class TenantResponse(BaseModel):
    id: int
    uuid: str
    name: str
    email: str
    status: int
    is_individual: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Respuesta paginada de tenants
class TenantPaginatedResponse(BaseModel):
    rows: list[TenantResponse]
    page: int
    page_size: int
    total_pages: int
    total_rows: int
```

### `app/schemas/user_schema.py`

```python
# Entrada para crear usuario de sistema (POST /api/v1/users)
class UserCreate(BaseModel):
    name: str
    email: EmailStr

# Entrada para editar usuario (PATCH)
class UserUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None

# Respuesta de usuario
class UserResponse(BaseModel):
    id: int
    uuid: str
    name: str
    email: str
    status: str
    is_system_user: bool
    activation_token: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Respuesta paginada de usuarios
class UserPaginatedResponse(BaseModel):
    rows: list[UserResponse]
    page: int
    page_size: int
    total_pages: int
    total_rows: int
```

Implementa exactamente estos schemas. No agregues campos extra.

---

## 4. Repositories

### Reglas generales para ambos repositories
- Solo queries SQLAlchemy. Sin lógica de negocio.
- Nunca `commit` ni `rollback`. Solo `db.session.add()` y `db.session.flush()`.
- Usar `joinedload` cuando se necesiten relaciones.
- Evitar N+1 siempre.
- Type hints obligatorios en todos los métodos.

### `app/repositories/tenant_repository.py`

Implementa la clase `TenantRepository` con estos métodos exactos:

```python
def get_by_id(self, tenant_id: int) -> Tenant | None
def get_by_uuid(self, uuid: str) -> Tenant | None
def get_by_email(self, email: str) -> Tenant | None
def get_by_name(self, name: str) -> Tenant | None
def get_all(self, page: int, page_size: int) -> tuple[list[Tenant], int]
    # Retorna (lista de tenants, total_rows). Aplica offset/limit.
def create(self, data: dict) -> Tenant
    # Recibe dict con los campos del modelo. Hace add + flush. Retorna el objeto Tenant.
def update(self, tenant: Tenant, data: dict) -> Tenant
    # Actualiza solo los campos presentes en data. Hace flush. Retorna el objeto actualizado.
def get_by_filters(self, search_text: str, page: int, page_size: int) -> tuple[list[Tenant], int]
    # Busca por ILIKE en name y email. OR entre ambos campos.
    # Retorna (lista, total_rows).
```

### `app/repositories/user_repository.py`

Implementa la clase `UserRepository` con estos métodos exactos:

```python
def get_by_id(self, user_id: int) -> User | None
def get_by_uuid(self, uuid: str) -> User | None
def get_by_email(self, email: str) -> User | None
def get_all(self, page: int, page_size: int, tenant_id: int | None = None) -> tuple[list[User], int]
    # Si tenant_id viene, filtra usuarios asociados a ese tenant via tenant_users.
    # Si es None, retorna todos (uso exclusivo de /api/v1/users sistema).
def create(self, data: dict) -> User
    # Hace add + flush. Retorna el objeto User.
def update(self, user: User, data: dict) -> User
def get_by_filters(self, search_text: str, page: int, page_size: int, tenant_id: int | None = None) -> tuple[list[User], int]
    # Busca por ILIKE en name y email. OR entre ambos campos.
    # Si tenant_id viene, agrega filtro JOIN con tenant_users para ese tenant.
    # Si es None, busca en todos los usuarios.
def add_user_to_tenant(self, user_id: int, tenant_id: int) -> None
    # Inserta en tabla tenant_users. Hace flush.
```

---

## 5. Services

### Reglas generales para ambos services
- Solo lógica de negocio. Sin queries directas a `db`.
- Maneja SIEMPRE el `commit` y el `rollback` (incluso en operaciones de una sola tabla).
- Usa las excepciones custom de `app/exceptions/`.
- Retorna siempre el schema de respuesta, nunca el modelo SQLAlchemy.
- Type hints obligatorios.
- Docstrings Google Style en métodos complejos.

### `app/services/tenant_service.py`

Implementa la clase `TenantService` con estos métodos:

#### `create(self, data: TenantWithOwnerCreate) -> TenantResponse`
Lógica exacta:
1. Verificar que no exista un `Tenant` con `data.tenant.email` usando `tenant_repository.get_by_email()`. Si existe → lanzar `TenantAlreadyExistsException("Tenant con email {email} ya existe")`.
2. Verificar que no exista un `Tenant` con `data.tenant.name` usando `tenant_repository.get_by_name()`. Si existe → lanzar `TenantAlreadyExistsException("Tenant con nombre {name} ya existe")`.
3. Verificar que no exista un `User` con `data.user.email` usando `user_repository.get_by_email()`. Si existe → lanzar `UserAlreadyExistsException("Usuario con email {email} ya existe")`.
4. Generar `uuid` para el tenant usando `generate_uuid()` de `utils.py`.
5. Crear el tenant con `status=0` (pending) usando `tenant_repository.create()`.
6. Generar `uuid` para el user usando `generate_uuid()`.
7. Generar `activation_token` usando `generate_activation_token(data.user.email, data.user.name)`.
8. Crear el usuario con: `status="pending"`, `is_system_user=False`, `activation_token` generado, `auth_provider=None`, `auth_provider_user_id=None`, `last_login=None`.
9. Asociar el usuario al tenant con `user_repository.add_user_to_tenant()`.
10. `db.session.commit()`.
11. En caso de excepción durante pasos 4-9: `db.session.rollback()` y lanzar `TenantCreationException(str(e))`.
12. Retornar `TenantResponse.model_validate(tenant)`.

#### `get_by_id(self, tenant_id: int) -> TenantResponse`
- Busca por id. Si no existe → `TenantNotFoundException`.
- Retorna `TenantResponse.model_validate(tenant)`.

#### `get_all(self, page: int, page_size: int) -> TenantPaginatedResponse`
- Llama a `tenant_repository.get_all(page, page_size)`.
- Calcula `total_pages = ceil(total_rows / page_size)`.
- Retorna `TenantPaginatedResponse`.

#### `update(self, tenant_id: int, data: TenantUpdate) -> TenantResponse`
- Busca el tenant por id. Si no existe → `TenantNotFoundException`.
- Si `data.email` viene y es distinto al actual, verificar que no exista otro tenant con ese email → `TenantAlreadyExistsException`.
- Si `data.name` viene y es distinto al actual, verificar que no exista otro tenant con ese nombre → `TenantAlreadyExistsException`.
- Llama a `tenant_repository.update()` con solo los campos no-None del data.
- `db.session.commit()`. En excepción: `db.session.rollback()`.
- Retorna `TenantResponse.model_validate(tenant)`.

#### `search(self, search_text: str, page: int, page_size: int) -> TenantPaginatedResponse`
- Llama a `tenant_repository.get_by_filters(search_text, page, page_size)`.
- Calcula `total_pages`.
- Retorna `TenantPaginatedResponse`.

### `app/services/user_service.py`

Implementa la clase `UserService` con estos métodos:

#### `create_system_user(self, data: UserCreate) -> UserResponse`
Lógica exacta:
1. Verificar que no exista un `User` con `data.email` → `UserAlreadyExistsException`.
2. Generar `uuid` con `generate_uuid()`.
3. Generar `activation_token` con `generate_activation_token(data.email, data.name)`.
4. Crear el usuario con: `status="pending"`, `is_system_user=True`, `activation_token` generado, resto nullable como None.
5. `db.session.commit()`. En excepción: `db.session.rollback()` y `UserCreationException`.
6. Retornar `UserResponse.model_validate(user)`.

#### `get_by_id(self, user_id: int, tenant_id: int | None = None) -> UserResponse`
- Busca el usuario por id. Si no existe → `UserNotFoundException`.
- Si `tenant_id` viene: verificar que el usuario esté asociado a ese tenant (que `tenant_id` esté en los ids de `user.tenants`). Si no está → `ForbiddenResourceException("No autorizado para acceder a este usuario")`.
- Retorna `UserResponse.model_validate(user)`.

#### `get_all(self, page: int, page_size: int, tenant_id: int | None = None) -> UserPaginatedResponse`
- Llama a `user_repository.get_all(page, page_size, tenant_id)`.
- Calcula `total_pages`.
- Retorna `UserPaginatedResponse`.

#### `update(self, user_id: int, data: UserUpdate, tenant_id: int | None = None) -> UserResponse`
- Busca el usuario por id. Si no existe → `UserNotFoundException`.
- Si `tenant_id` viene: verificar pertenencia al tenant → `ForbiddenResourceException`.
- Si `data.email` viene y es distinto al actual, verificar que no exista otro usuario con ese email → `UserAlreadyExistsException`.
- `db.session.commit()`. En excepción: `db.session.rollback()`.
- Retorna `UserResponse.model_validate(user)`.

#### `search(self, search_text: str, page: int, page_size: int, tenant_id: int | None = None) -> UserPaginatedResponse`
- Llama a `user_repository.get_by_filters(search_text, page, page_size, tenant_id)`.
- Calcula `total_pages`.
- Retorna `UserPaginatedResponse`.

---

## 6. Controladores (API)

### Reglas generales para ambos controladores
- Solo validación de entrada y respuesta HTTP.
- Nunca lógica de negocio ni acceso directo a repository o modelo.
- Obtener body con `request.get_json(silent=True)`. Si es `None` → lanzar `InvalidBodyException`.
- Dejar subir todas las excepciones custom al handler global. Nunca construir respuestas de error localmente.
- Toda respuesta exitosa usa el envoltorio `{"data": ..., "message": "success", "status": <código>}`.
- Los query params `page` y `page_size` tienen defaults: `page=1`, `page_size=20`. Obtenerlos con `request.args.get()` y castear a `int`.

### `app/api/v1/tenant.py`

Blueprint: `tenant_bp`, prefix `/api/v1/tenant`.

Endpoints:

#### `POST /api/v1/tenant` — Crear tenant con owner
```
Body: TenantWithOwnerCreate
Llama: tenant_service.create(data)
Response 201: {"data": TenantResponse.model_dump(), "message": "success", "status": 201}
```

#### `GET /api/v1/tenant` — Listar tenants paginado
```
Query params: page (int, default 1), page_size (int, default 20)
Llama: tenant_service.get_all(page, page_size)
Response 200: {"data": TenantPaginatedResponse.model_dump(), "message": "success", "status": 200}
```

#### `GET /api/v1/tenant/<int:tenant_id>` — Obtener tenant por id
```
Llama: tenant_service.get_by_id(tenant_id)
Response 200: {"data": TenantResponse.model_dump(), "message": "success", "status": 200}
```

#### `PATCH /api/v1/tenant/<int:tenant_id>` — Editar tenant
```
Body: TenantUpdate
Llama: tenant_service.update(tenant_id, data)
Response 200: {"data": TenantResponse.model_dump(), "message": "success", "status": 200}
```

#### `GET /api/v1/tenant/search` — Buscar tenants
```
Query params: q (str, requerido), page (int, default 1), page_size (int, default 20)
Si q está ausente o vacío → lanzar InvalidBodyException("Parámetro q es requerido")
Llama: tenant_service.search(q, page, page_size)
Response 200: {"data": TenantPaginatedResponse.model_dump(), "message": "success", "status": 200}
```

#### `GET /api/v1/tenant/users` — Listar usuarios del tenant
```
Header requerido: tenant_id (int). Si no viene → lanzar InvalidBodyException("Header tenant_id es requerido").
Query params: page (int, default 1), page_size (int, default 20)
Llama: user_service.get_all(page, page_size, tenant_id=tenant_id)
Response 200: {"data": UserPaginatedResponse.model_dump(), "message": "success", "status": 200}
```

#### `GET /api/v1/tenant/users/<int:user_id>` — Obtener usuario del tenant por id
```
Header requerido: tenant_id (int).
Llama: user_service.get_by_id(user_id, tenant_id=tenant_id)
Response 200: {"data": UserResponse.model_dump(), "message": "success", "status": 200}
```

#### `PATCH /api/v1/tenant/users/<int:user_id>` — Editar usuario del tenant
```
Header requerido: tenant_id (int).
Body: UserUpdate
Llama: user_service.update(user_id, data, tenant_id=tenant_id)
Response 200: {"data": UserResponse.model_dump(), "message": "success", "status": 200}
```

#### `GET /api/v1/tenant/users/search` — Buscar usuarios del tenant
```
Header requerido: tenant_id (int).
Query params: q (str, requerido), page (int, default 1), page_size (int, default 20)
Si q está ausente o vacío → lanzar InvalidBodyException("Parámetro q es requerido").
Llama: user_service.search(q, page, page_size, tenant_id=tenant_id)
IMPORTANTE: Este endpoint NUNCA retorna usuarios de otro tenant. El filtro por tenant_id es obligatorio.
Response 200: {"data": UserPaginatedResponse.model_dump(), "message": "success", "status": 200}
```

### Helper interno del controlador tenant.py

```python
def _get_tenant_id_from_header() -> int:
    """Lee y valida el header tenant_id. Lanza InvalidBodyException si falta o no es int."""
```

Llama a este helper en todos los endpoints de `/api/v1/tenant/users`.

---

### `app/api/v1/users.py`

Blueprint: `users_bp`, prefix `/api/v1/users`.
Estos endpoints son para usuarios de sistema. `tenant_id` es siempre `None` en las llamadas al service.

#### `POST /api/v1/users` — Crear usuario de sistema
```
Body: UserCreate
Llama: user_service.create_system_user(data)
Response 201: {"data": UserResponse.model_dump(), "message": "success", "status": 201}
```

#### `GET /api/v1/users` — Listar usuarios de sistema paginado
```
Query params: page (int, default 1), page_size (int, default 20)
Llama: user_service.get_all(page, page_size, tenant_id=None)
Response 200: {"data": UserPaginatedResponse.model_dump(), "message": "success", "status": 200}
```

#### `GET /api/v1/users/<int:user_id>` — Obtener usuario de sistema por id
```
Llama: user_service.get_by_id(user_id, tenant_id=None)
Response 200: {"data": UserResponse.model_dump(), "message": "success", "status": 200}
```

#### `PATCH /api/v1/users/<int:user_id>` — Editar usuario de sistema
```
Body: UserUpdate
Llama: user_service.update(user_id, data, tenant_id=None)
Response 200: {"data": UserResponse.model_dump(), "message": "success", "status": 200}
```

#### `GET /api/v1/users/search` — Buscar usuarios de sistema
```
Query params: q (str, requerido), page (int, default 1), page_size (int, default 20)
Si q está ausente o vacío → lanzar InvalidBodyException("Parámetro q es requerido").
Llama: user_service.search(q, page, page_size, tenant_id=None)
Response 200: {"data": UserPaginatedResponse.model_dump(), "message": "success", "status": 200}
```

---

## 7. Unit Tests

### Reglas de testing
- Framework: Pytest.
- Mocks con `pytest-mock` (`mocker` fixture).
- No usar base de datos real.
- Cubrir: camino feliz + cada excepción que el método puede lanzar + ramas de validación.
- Un archivo de test por capa (service y api).

### `tests/unit/test_tenant_service.py`

Cubre exactamente estos casos:

**`test_create_tenant_success`**
- Mock `tenant_repository.get_by_email` → None
- Mock `tenant_repository.get_by_name` → None
- Mock `user_repository.get_by_email` → None
- Mock `tenant_repository.create` → objeto Tenant válido
- Mock `user_repository.create` → objeto User válido
- Mock `user_repository.add_user_to_tenant` → None
- Mock `db.session.commit`
- Verificar que retorna `TenantResponse` con los datos correctos.

**`test_create_tenant_email_already_exists`**
- Mock `tenant_repository.get_by_email` → objeto Tenant existente
- Verificar que lanza `TenantAlreadyExistsException`.

**`test_create_tenant_name_already_exists`**
- Mock `tenant_repository.get_by_email` → None
- Mock `tenant_repository.get_by_name` → objeto Tenant existente
- Verificar que lanza `TenantAlreadyExistsException`.

**`test_create_tenant_user_email_already_exists`**
- Mock `tenant_repository.get_by_email` → None
- Mock `tenant_repository.get_by_name` → None
- Mock `user_repository.get_by_email` → objeto User existente
- Verificar que lanza `UserAlreadyExistsException`.

**`test_get_tenant_by_id_success`**
- Mock `tenant_repository.get_by_id` → objeto Tenant válido
- Verificar que retorna `TenantResponse`.

**`test_get_tenant_by_id_not_found`**
- Mock `tenant_repository.get_by_id` → None
- Verificar que lanza `TenantNotFoundException`.

**`test_get_all_tenants`**
- Mock `tenant_repository.get_all` → (lista de Tenants, total)
- Verificar que retorna `TenantPaginatedResponse` con `total_pages` calculado correctamente.

**`test_update_tenant_success`**
- Mock `tenant_repository.get_by_id` → objeto Tenant existente
- Mock `tenant_repository.get_by_email` → None (email libre)
- Mock `tenant_repository.update` → objeto Tenant actualizado
- Verificar que retorna `TenantResponse`.

**`test_update_tenant_not_found`**
- Mock `tenant_repository.get_by_id` → None
- Verificar que lanza `TenantNotFoundException`.

**`test_update_tenant_email_conflict`**
- Mock `tenant_repository.get_by_id` → Tenant con email distinto al que se quiere poner
- Mock `tenant_repository.get_by_email` → otro Tenant existente con ese email
- Verificar que lanza `TenantAlreadyExistsException`.

**`test_search_tenants`**
- Mock `tenant_repository.get_by_filters` → (lista, total)
- Verificar que retorna `TenantPaginatedResponse`.

### `tests/unit/test_user_service.py`

Cubre exactamente estos casos:

**`test_create_system_user_success`**
- Mock `user_repository.get_by_email` → None
- Mock `user_repository.create` → objeto User con `is_system_user=True`
- Verificar que retorna `UserResponse` con `is_system_user=True`.

**`test_create_system_user_email_exists`**
- Mock `user_repository.get_by_email` → User existente
- Verificar que lanza `UserAlreadyExistsException`.

**`test_get_user_by_id_success_no_tenant`**
- Mock `user_repository.get_by_id` → User válido
- Llamar con `tenant_id=None`
- Verificar que retorna `UserResponse` sin verificar pertenencia.

**`test_get_user_by_id_not_found`**
- Mock `user_repository.get_by_id` → None
- Verificar que lanza `UserNotFoundException`.

**`test_get_user_by_id_forbidden`**
- Mock `user_repository.get_by_id` → User que pertenece a tenant 99
- Llamar con `tenant_id=1`
- Verificar que lanza `ForbiddenResourceException`.

**`test_get_all_users_with_tenant`**
- Mock `user_repository.get_all(page, page_size, tenant_id=5)` → (lista, total)
- Verificar que retorna `UserPaginatedResponse` filtrada.

**`test_update_user_forbidden`**
- Mock `user_repository.get_by_id` → User que pertenece a tenant 99
- Llamar con `tenant_id=1`
- Verificar que lanza `ForbiddenResourceException`.

**`test_search_users_with_tenant`**
- Mock `user_repository.get_by_filters(q, page, page_size, tenant_id=5)` → (lista, total)
- Verificar que el resultado no incluye usuarios de otro tenant (el filtro se aplica en el repo).

### `tests/unit/test_tenant_api.py`

Usa `Flask test client`. Mockea el service completo, no el repository.

Cubre:

**`test_post_tenant_success`** → 201, estructura `{"data", "message", "status"}`.

**`test_post_tenant_missing_body`** → body None → 400.

**`test_post_tenant_validation_error`** → body con campos inválidos → 400.

**`test_post_tenant_already_exists`** → service lanza `TenantAlreadyExistsException` → handler retorna 409.

**`test_get_tenant_by_id_success`** → 200.

**`test_get_tenant_by_id_not_found`** → service lanza `TenantNotFoundException` → 404.

**`test_get_tenant_users_missing_header`** → sin header `tenant_id` → 400.

**`test_get_tenant_users_search_missing_q`** → sin query param `q` → 400.

**`test_get_tenant_users_search_success`** → con header `tenant_id` y `q` → 200.

### `tests/unit/test_user_api.py`

Cubre:

**`test_post_system_user_success`** → 201.

**`test_post_system_user_missing_body`** → 400.

**`test_post_system_user_email_exists`** → service lanza `UserAlreadyExistsException` → 409.

**`test_get_system_user_by_id_success`** → 200.

**`test_get_system_user_not_found`** → service lanza `UserNotFoundException` → 404.

**`test_search_system_users_missing_q`** → 400.

**`test_search_system_users_success`** → 200.

---

## 8. Handlers globales requeridos

En `app/__init__.py` (o en un módulo de handlers que registres en el factory), asegúrate de tener registrados los siguientes handlers. Si ya existen, no los dupliques:

```python
@app.errorhandler(TenantNotFoundException)       # → 404, code: TENANT_NOT_FOUND
@app.errorhandler(TenantAlreadyExistsException)  # → 409, code: TENANT_ALREADY_EXISTS
@app.errorhandler(TenantCreationException)       # → 500, code: TENANT_CREATION_ERROR
@app.errorhandler(UserNotFoundException)         # → 404, code: USER_NOT_FOUND
@app.errorhandler(UserAlreadyExistsException)    # → 409, code: USER_ALREADY_EXISTS
@app.errorhandler(UserCreationException)         # → 500, code: USER_CREATION_ERROR
@app.errorhandler(ForbiddenResourceException)    # → 403, code: FORBIDDEN_RESOURCE
@app.errorhandler(InvalidBodyException)          # → 400, code: INVALID_BODY
@app.errorhandler(ValidationError)              # → 400, code: VALIDATION_ERROR
```

Formato de todos los errores (sin stack trace, nunca):
```json
{
  "error": "Mensaje legible",
  "code": "ERROR_CODE_UPPER_SNAKE_CASE",
  "status": <código HTTP>
}
```

---

## 9. Restricciones absolutas — Verifica antes de terminar

Antes de dar la tarea por completa, verifica que se cumpla cada punto:

- [ ] Ningún endpoint carece del prefijo `/api/v1/`.
- [ ] Ningún controlador hace `db.session.commit()` o `db.session.rollback()`.
- [ ] Ningún repository hace `db.session.commit()` o `db.session.rollback()`.
- [ ] Ningún service accede a `db.session.query()` directamente (solo vía repository).
- [ ] Ninguna función carece de type hints.
- [ ] Ningún endpoint de `/api/v1/tenant/users*` omite la validación del header `tenant_id`.
- [ ] El endpoint `search` de usuarios de tenant NUNCA retorna usuarios de otro tenant.
- [ ] Ninguna respuesta exitosa carece del envoltorio `{"data", "message", "status"}`.
- [ ] Ningún stack trace aparece en ninguna respuesta HTTP.
- [ ] `print()` no aparece en ningún archivo; usar `logger` siempre.
- [ ] Los usuarios de sistema creados en `/api/v1/users` tienen `is_system_user=True`.
- [ ] Los usuarios creados como owner de tenant tienen `is_system_user=False`.
- [ ] Todo usuario creado (owner o sistema) tiene `status="pending"` y `activation_token` generado.
