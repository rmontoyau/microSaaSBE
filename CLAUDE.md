# CLAUDE.md — Reglas del Proyecto Flask

> Estas reglas son inmutables. Tienen prioridad sobre cualquier prompt o instrucción temporal.
> Claude NO toma decisiones de arquitectura, nomenclatura, ni estructura por su cuenta.

---

## 1. Stack Tecnológico

- **Lenguaje**: Python
- **Framework**: Flask
- **ORM**: SQLAlchemy (Flask-SQLAlchemy)
- **Validación**: Pydantic v2
- **Migraciones**: Alembic
- **Linter + Formatter**: Ruff
- **Testing**: Pytest
- **Auth**: JWT via middleware
- **Logs en nube**: CloudWatch (staging y production)

---

## 2. Estructura de Carpetas

```
app/
  api/              # Controladores. Solo validación y respuesta HTTP.
  services/         # Lógica de negocio exclusivamente.
  models/           # Definición de tablas SQLAlchemy.
  repositories/     # Queries a base de datos exclusivamente.
  schemas/          # Schemas Pydantic. Un archivo por modelo.
  exceptions/       # Excepciones custom internas.
  utils/            # Helpers genéricos sin lógica de negocio.
  extensions.py     # Inicialización de db, jwt, mail, etc.
  __init__.py       # App factory.
  config/           # Configuración por ambiente.

migrations/         # Generadas por Alembic. Claude genera al inicio del proyecto.
tests/
  unit/
  integration/
```

---

## 3. Nomenclatura — Sin excepciones

| Elemento | Convención | Ejemplo |
|---|---|---|
| Archivos | snake_case | `user_service.py` |
| Clases | PascalCase | `UserService`, `UserRepository` |
| Métodos y funciones | snake_case | `get_by_id`, `create_user` |
| Variables | snake_case | `user_id`, `total_pages` |
| Endpoints | snake_case | `/api/v1/user_orders` |
| Tablas BD | snake_case | `user_orders` |
| Variables de entorno | UPPER_SNAKE_CASE | `DATABASE_URL`, `JWT_SECRET_KEY` |
| Schemas Pydantic | PascalCase + sufijo | `UserCreate`, `UserResponse` |

### Métodos estándar en Repository

Usar siempre estos nombres, sin variaciones:

```python
get_by_id()
get_all()
create()
update()
delete()
get_by_filters()  # para queries con múltiples filtros
```

---

## 4. Separación de Capas — Regla estricta

### api/ (Controladores)
- **SOLO** valida datos de entrada con Pydantic.
- **SOLO** llama al service correspondiente.
- **SOLO** retorna respuesta HTTP.
- **NUNCA** contiene lógica de negocio.
- **NUNCA** accede a Repository o Model directamente.
- Toda la lógica del controlador va dentro de un try/except. El except loguea con `logger.exception()` y re-lanza la excepción especifica para el endpoint.

```python
# CORRECTO
logger = logging.getLogger(__name__)

@bp.route("/api/v1/users", methods=["POST"])
def create_user():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = UserCreate(**body)
        result = user_service.create(data)
        return jsonify({
            "data": result.model_dump(),
            "message": "success",
            "status": 201
        }), 201
    except Exception as e:
        logger.exception(e, exc_info=True)
        return jsonify({"error": str(e)}), 409 

# INCORRECTO — lógica de negocio en el controlador
@bp.route("/api/v1/users", methods=["POST"])
def create_user():
    user = User(name=request.json["name"])
    db.session.add(user)
    db.session.commit()
    return jsonify(user.id), 201
```

### services/ (Lógica de negocio)
- **SOLO** contiene lógica de negocio.
- **NUNCA** accede a `db` directamente.
- **NUNCA** hace queries SQL.
- Llama a Repository para acceso a datos.
- Maneja transacciones cuando involucra 2 o más tablas.
- Lanza excepciones custom de `exceptions/`.

### repositories/ (Acceso a datos)
- **SOLO** contiene queries SQLAlchemy.
- **NUNCA** contiene lógica de negocio.
- Recibe y retorna objetos del modelo o tipos primitivos.
- Evita N+1 siempre (ver sección 8).

### models/ (Definición de tablas)
- **SOLO** define la estructura de la tabla.
- **NUNCA** contiene queries.
- **NUNCA** contiene lógica de negocio.

### schemas/ (Pydantic)
- Un archivo por modelo: `user_schema.py`, `order_schema.py`.
- Separar siempre schema de entrada y salida:
  - `UserCreate` → entrada (POST/PUT)
  - `UserUpdate` → entrada parcial (PATCH)
  - `UserResponse` → salida

---

## 5. Versionado de API

- Todos los endpoints bajo `/api/v1/`.
- Al introducir un **breaking change**: crear `/api/v2/` y mantener `/api/v1/` operativo.
- Solo los breaking changes obligan a una nueva versión. Los cambios no-breaking se aplican sobre la versión existente.

### Qué cuenta como breaking change (obliga a nueva versión)
- Eliminar o renombrar un campo de la respuesta o del request.
- Cambiar el tipo de un campo existente (`int` → `string`, etc.).
- Cambiar la semántica de un campo o endpoint (mismo nombre, distinto significado).
- Hacer obligatorio un campo de entrada que antes era opcional.
- Cambiar códigos de estado HTTP o la estructura del error para un caso ya existente.

### Qué NO es breaking change (se aplica sobre la versión actual)
- Agregar un campo **opcional** nuevo al request.
- Agregar un campo nuevo a la respuesta.
- Agregar un endpoint nuevo.
- Agregar un valor nuevo a un enum **si el cliente ya tolera valores desconocidos**.

```python
# CORRECTO
/api/v1/users
/api/v1/user_orders

# INCORRECTO
/api/users
/users
```

---

## 6. Autenticación y Autorización

### Autenticación y autorización global → middleware
- JWT manejado exclusivamente en middleware.
- El middleware valida la identidad (token válido) y los **roles/permisos globales** (ej. `admin`, `user`) antes de llegar al controlador.
- Si la autenticación o el rol global falla, el middleware corta la petición antes del controlador.

### Autorización a nivel de recurso → service
- La autorización que depende de los **datos** (ej. "¿este usuario es dueño de ESTA orden?") es lógica de negocio y vive en el **service**.
- El service lanza una excepción custom `ForbiddenResourceException` cuando el usuario autenticado no tiene acceso al recurso concreto.
- El handler global la convierte a HTTP 403.
- **Nunca** validar permisos en el repository.

```python
# CORRECTO — autorización por recurso en el service
def get_order(self, order_id: int, current_user_id: int) -> OrderResponse:
    order = self.order_repository.get_by_id(order_id)
    if order is None:
        raise OrderNotFoundException(f"Order {order_id} not found")
    if order.user_id != current_user_id:
        raise ForbiddenResourceException("No autorizado para esta orden")
    return OrderResponse.model_validate(order)
```

---

## 7. Manejo de Errores

### Excepciones internas (`exceptions/`)
Usar excepciones custom en services y repositories:

```python
# app/modules/exceptions/user_exceptions.py
class UserNotFoundException(Exception):
    pass

class UserAlreadyExistsException(Exception):
    pass
```

### Try/except en controladores → loguear y re-lanzar
- Todo el cuerpo de cada función controladora va dentro de un bloque try/except.
- El `except` **siempre** hace dos cosas: loguear el traceback completo con `logger.exception()` y re-lanzar la excepción con `raise`.
- El `except` **nunca** construye la respuesta HTTP ni decide el código de estado: eso es exclusivo del handler global.
- El propósito del try/except en el controlador es garantizar que **todo error quede logueado con contexto** (endpoint, método HTTP) antes de subir al handler global.

```python
# CORRECTO — loguea con contexto y re-lanza
logger = logging.getLogger(__name__)

@bp.route("/api/v1/users", methods=["POST"])
def create_user():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("JSON válido")
        data = UserCreate(**body)
        result = user_service.create(data)
        return jsonify({
            "data": result.model_dump(),
            "message": "success",
            "status": 201
        }), 201
    except Exception as e:
        logger.exception("Error en POST /api/v1/users")
        return jsonify({"error": str(e)}), 409 

# INCORRECTO — construye la respuesta HTTP en el controlador
try:
    result = user_service.create(data)
except UserAlreadyExistsException as e:
    return jsonify({"error": str(e)}), 409  # NUNCA: el formato vive en el handler global
```

### Handler global → único responsable de formatear errores HTTP
- El formateo de errores HTTP ocurre en **un único lugar**: handlers globales registrados a nivel de app (`@app.errorhandler`).
- Cada excepción custom tiene su handler registrado, que mapea al código HTTP y al mensaje correspondiente.
- El mensaje en la respuesta al cliente es **texto fijo por tipo de excepción**, nunca `str(e)`. Esto evita exponer detalles internos al cliente.
- El handler global **no** vuelve a loguear: el log ya ocurrió en el controlador. Si la excepción viene de fuera del controlador (middleware, etc.), el handler sí loguea.
- Debe existir un handler de último recurso para `Exception` genérica que retorne 500.

```python
# app/__init__.py (o módulo de handlers)
@app.errorhandler(UserNotFoundException)
def handle_user_not_found(e):
    return jsonify({
        "error": "Recurso no encontrado",
        "code": "USER_NOT_FOUND",
        "status": 404
    }), 404

@app.errorhandler(UserAlreadyExistsException)
def handle_user_already_exists(e):
    return jsonify({
        "error": "El recurso ya existe",
        "code": "USER_ALREADY_EXISTS",
        "status": 409
    }), 409

# Handler de último recurso — errores no contemplados
@app.errorhandler(Exception)
def handle_unexpected_error(e):
    logger.exception("Error inesperado no controlado")
    return jsonify({
        "error": "Error interno del servidor",
        "code": "INTERNAL_ERROR",
        "status": 500
    }), 500
```

### Stack trace → nunca en la respuesta HTTP
- El stack trace **nunca** se incluye en el JSON de respuesta, en ningún ambiente.
- El stack trace va únicamente al log (consola en local/dev, CloudWatch en staging/production), usando `logger.exception()`.

### Formato estándar de error (todos los ambientes)
```json
{
  "error": "Mensaje legible, texto fijo por tipo de excepción",
  "code": "ERROR_CODE_EN_UPPER_SNAKE_CASE",
  "status": 400
}
```

---

## 8. Formato Estándar de Respuestas

**Regla:** TODA respuesta exitosa usa el envoltorio `{"data", "message", "status"}`. Sin excepciones. El frontend siempre parsea la misma estructura. El ejemplo de la sección 4 debe seguir este formato.

### Respuesta exitosa con data
```json
{
  "data": {},
  "message": "success",
  "status": 200
}
```

### Respuesta sin data
```python
return None  # El controlador retorna 204 No Content (sin body, sin envoltorio)
```

### Lista vacía
```python
# data contiene la lista vacía; nunca null
{
  "data": [],
  "message": "success",
  "status": 200
}
```

### Respuesta paginada
La metadata de paginación va dentro de `data`, manteniendo el envoltorio estándar:
```json
{
  "data": {
    "rows": [],
    "page": 1,
    "total_pages": 10,
    "total_rows": 100
  },
  "message": "success",
  "status": 200
}
```

### Ejemplo de controlador alineado al envoltorio
```python
# CORRECTO — coherente con la sección 4
@bp.route("/api/v1/users", methods=["POST"])
def create_user():
    data = UserCreate(**request.get_json(silent=True) or {})
    result = user_service.create(data)
    return jsonify({
        "data": result.model_dump(),
        "message": "success",
        "status": 201
    }), 201
```

---

## 9. Transacciones

- El **service** maneja SIEMPRE el `commit` y el `rollback`, en todos los casos (escriba en una o en varias tablas).
- El **repository** NUNCA hace `commit` ni `rollback`. Solo hace `db.session.add()` / `db.session.flush()` y queries.
- Una sola regla, sin distinguir single-table de multi-table: el repository prepara, el service confirma.
- Usar `db.session` con manejo explícito de commit y rollback en el service.

```python
# CORRECTO — el service confirma, siempre
def create_order(self, data: OrderCreate) -> OrderResponse:
    try:
        order = self.order_repository.create(data)        # solo add/flush
        self.inventory_repository.decrement(data.product_id, data.quantity)
        db.session.commit()                               # commit en el service
        return OrderResponse.model_validate(order)
    except Exception as e:
        db.session.rollback()                             # rollback en el service
        raise OrderCreationException(str(e)) from e

# CORRECTO — repository solo prepara, sin commit
def create(self, data: OrderCreate) -> Order:
    order = Order(**data.model_dump())
    db.session.add(order)
    db.session.flush()   # asigna PK sin cerrar la transacción; NUNCA commit
    return order

# INCORRECTO — commit en el repository
def create(self, data):
    order = Order(**data.model_dump())
    db.session.add(order)
    db.session.commit()  # NUNCA: el commit es responsabilidad del service
```

---

## 10. Prevención de N+1

- **Siempre** usar `joinedload` o `selectinload` cuando se necesiten relaciones.
- **Nunca** cargar relaciones dentro de un loop.
- **Nunca** hacer queries dentro de un loop.

```python
# CORRECTO
users = db.session.query(User).options(
    joinedload(User.orders)
).all()

# INCORRECTO — N+1
users = db.session.query(User).all()
for user in users:
    print(user.orders)  # Query por cada usuario
```

---

## 11. Timezone y Fechas

- **Base de datos**: Almacenar siempre en UTC.
- **Cliente**: Envía su timezone en el header `X-Timezone: America/Bogota`.
- **API**: Convierte UTC → timezone del cliente al responder.
- **Default**: Si no viene el header `X-Timezone`, usar UTC.
- **Timezone inválido**: Si el valor del header no es una zona válida, hacer fallback a UTC y registrar `logger.warning`. Nunca lanzar error al cliente por un timezone inválido.
- **Formato**: ISO 8601 siempre (`2024-01-15T10:30:00Z`).

```python
# CORRECTO — conversión robusta con fallback a UTC
import logging
from zoneinfo import ZoneInfo
from datetime import datetime

logger = logging.getLogger(__name__)

def to_client_timezone(dt: datetime, tz_header: str | None) -> datetime:
    try:
        client_tz = ZoneInfo(tz_header) if tz_header else ZoneInfo("UTC")
    except Exception:
        logger.warning("Timezone inválido en X-Timezone: %s. Fallback a UTC.", tz_header)
        client_tz = ZoneInfo("UTC")
    return dt.astimezone(client_tz)
```

---

## 12. Validación con Pydantic

- La validación ocurre **en el controlador**, antes de llamar al service.
- **Nunca** pasar `request.json` directamente al service sin validar.
- Usar siempre el schema de entrada correspondiente.
- **Antes** de instanciar el schema, obtener el body con `request.get_json(silent=True)` y validar que no sea `None`. Si lo es (body vacío o `Content-Type` no JSON), lanzar `InvalidBodyException` → HTTP 400 con `code` `INVALID_BODY`.
- El `ValidationError` de Pydantic se maneja en el handler global y se convierte a HTTP 400 con `code` `VALIDATION_ERROR`.

```python
# CORRECTO
body = request.get_json(silent=True)
if body is None:
    raise InvalidBodyException("Body ausente o no es JSON válido")
data = UserCreate(**body)            # ValidationError → handler global (400)
result = user_service.create(data)

# INCORRECTO — revienta sin formato si el body es None o no es JSON
data = UserCreate(**request.json)
result = user_service.create(request.json)
```

```python
# Handler global para el ValidationError de Pydantic
from pydantic import ValidationError

@app.errorhandler(ValidationError)
def handle_validation_error(e):
    return jsonify({
        "error": "Datos de entrada inválidos",
        "code": "VALIDATION_ERROR",
        "status": 400
    }), 400
```

---

## 13. Serialización de Respuestas

- Pydantic serializa todas las respuestas.
- Usar `.model_dump()` para convertir a dict antes de `jsonify`.
- El service retorna siempre el schema de respuesta, nunca el modelo SQLAlchemy directamente.

```python
# CORRECTO — en el service
return UserResponse.model_validate(user)

# INCORRECTO — retornar modelo SQLAlchemy
return user
```

---

## 14. Type Hints

- **Obligatorios** en todos los métodos y funciones.
- **Obligatorios** en parámetros y valor de retorno.

```python
# CORRECTO
def get_by_id(self, user_id: int) -> UserResponse | None:
    ...

# INCORRECTO
def get_by_id(self, user_id):
    ...
```

---

## 15. Docstrings

- **Obligatorios** en métodos con lógica compleja.
- Formato Google Style.

```python
def create_order(self, data: OrderCreate) -> OrderResponse:
    """
    Crea una orden y descuenta el inventario en una sola transacción.

    Args:
        data: Schema validado con los datos de la orden.

    Returns:
        OrderResponse con la orden creada.

    Raises:
        OrderCreationException: Si falla la creación o el descuento de inventario.
        InsufficientStockException: Si no hay stock suficiente.
    """
```

---

## 16. Logging

- Usar el módulo estándar `logging` de Python.
- Nivel mínimo por ambiente: **local/dev** → `DEBUG`; **staging** → `INFO`; **production** → `WARNING`.
- En **local y dev**: logs en consola.
- En **staging y production**: logs en CloudWatch.
- **Nunca** usar `print()` para logs.

```python
import logging
logger = logging.getLogger(__name__)

logger.debug("Query ejecutada: %s", query)
logger.info("Usuario creado: %s", user_id)
logger.warning("Intento de acceso sin timezone header")
logger.error("Error en transacción: %s", str(e))
logger.critical("Conexión a BD perdida")
```

---

## 17. Variables de Entorno

- Separadas por `_` en UPPER_SNAKE_CASE.
- En **local**: archivo `.env` con `python-dotenv`.
- En **dev/staging/production**: variables del sistema o secret manager.
- **Nunca** hardcodear valores de configuración en el código.

```bash
# Ejemplos de nombres estándar
DATABASE_URL=
JWT_SECRET_KEY=
JWT_EXPIRATION_MINUTES=
FLASK_ENV=
AWS_REGION=
CLOUDWATCH_LOG_GROUP=
```

---

## 18. Ambientes

| Ambiente | Config | Logs | .env |
|---|---|---|---|
| local | `config/local.py` | Consola | Sí |
| dev | `config/dev.py` | Consola | No |
| staging | `config/staging.py` | CloudWatch | No |
| production | `config/production.py` | CloudWatch | No |

---

## 19. Testing

- **Framework**: Pytest.
- **Cobertura mínima global**: 80% de líneas.
- **Capas críticas** (services, repositories, transacciones, paginación): cubrir todas las **ramas** (branch coverage) y, obligatoriamente, los **caminos de error** — cada excepción que el código puede lanzar tiene su test. El objetivo es probar el comportamiento, no inflar el porcentaje de líneas.
- No se exige 100% de cobertura de líneas: priorizar ramas y casos de fallo sobre líneas triviales (getters, `__repr__`, etc.).
- **Unit tests**: Aislados con mocks. Cada método con lógica tiene su test, incluyendo sus ramas de error.
- **Integration tests**: Con base de datos de prueba real.
- Estructura:

```
tests/
  unit/
    test_user_service.py
    test_user_repository.py
    test_user_api.py
  integration/
    test_user_flow.py
```

- **Nunca** usar la base de datos de producción o desarrollo en tests.
- Usar fixtures de Pytest para setup y teardown.

```python
# CORRECTO — unit test con mock
def test_get_user_by_id(mocker):
    mock_repo = mocker.patch("app.modules.services.user_service.user_repository")
    mock_repo.get_by_id.return_value = UserResponse(id=1, name="Test")

    result = user_service.get_by_id(1)

    mock_repo.get_by_id.assert_called_once_with(1)
    assert result.id == 1
```

---

## 20. Migraciones con Alembic

- Claude genera las migraciones iniciales al inicio del proyecto.
- Después del setup inicial, las migraciones las genera el desarrollador.
- **Nunca** modificar una migración ya aplicada en producción.
- Nombre de archivo de migración: descriptivo en snake_case.

```bash
# Comando estándar para generar migración
alembic revision --autogenerate -m "create_users_table"
alembic upgrade head
```

---

## 21. Formato de Código — Ruff

- Ruff es el único linter y formateador. No usar black, flake8, ni isort por separado.
- Ruff decide el estilo de imports automáticamente.
- Ejecutar antes de cada commit:

```bash
ruff check .
ruff format .
```

---

## 22. Lo que Claude NUNCA debe hacer

- Poner lógica de negocio en controladores o repositories.
- Hacer queries en services o controladores.
- Usar `print()` para logs.
- Hardcodear strings de configuración.
- Retornar modelos SQLAlchemy directamente desde services.
- Hacer queries dentro de loops.
- Omitir type hints en cualquier función.
- Crear endpoints sin prefijo `/api/v1/`.
- Hacer `commit` o `rollback` de la sesión DB desde un repository (siempre es responsabilidad del service).
- Inventar nombres de variables de entorno que no sigan UPPER_SNAKE_CASE con `_`.
- Incluir el stack trace en la respuesta HTTP en cualquier ambiente (solo va al log).
- Construir la respuesta de error o decidir el código HTTP fuera del handler global.
- Escribir un controlador sin envolver su lógica en try/except que loguee con `logger.exception()` y re-lance con `raise`.
- Usar `str(e)` como mensaje de error en la respuesta al cliente; el mensaje es texto fijo por tipo de excepción.
- Validar permisos en el repository (la autorización por recurso vive en el service; ver sección 6).
- Devolver una respuesta exitosa sin el envoltorio `{"data", "message", "status"}` (salvo 204 No Content).
- Omitir el handler de último recurso para `Exception` genérica en el handler global.
