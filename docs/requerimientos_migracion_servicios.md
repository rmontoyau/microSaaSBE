# Requerimientos — Migración de Planes a Servicios

> Documento generado a partir de las decisiones de diseño discutidas.
> Es la fuente de verdad para implementar los cambios al modelo de datos y la lógica de negocio.

---

## 1. Contexto y Objetivo

El sistema migra de un modelo basado en **planes con límites granulares por recurso** (`PlanLimits`) a un modelo basado en **servicios por dominio**. El cambio central es que los límites configurables por recurso (`ResourceKey`) desaparecen y son reemplazados por un único límite relevante: las **conversaciones mensuales**, que tiene sus propias reglas de acumulación, rollover y consumo.

Se mantiene un único plan llamado **"básico"**. Su rol cambia: ya no define límites por recurso, sino que ancla el precio base, la cantidad de conversaciones incluidas por período, y las condiciones generales de la suscripción.

---

## 2. Arquitectura de Dominios

### 2.1 Relación Tenant — Dominio

Cada tenant tiene uno o más dominios. La relación es **1:N desde el inicio**. En esta etapa del proyecto cada tenant operará con un único dominio, pero la arquitectura debe soportar múltiples dominios sin cambios estructurales futuros.

La tabla `tenant_domains` ya existe en el modelo actual y es la entidad correcta. Se mantiene y se convierte en el eje central de la arquitectura de servicios, ya que todos los servicios, addons y configuraciones viven por dominio.

### 2.2 Servicios incluidos por dominio

Todo dominio activo incluye los siguientes servicios sin costo adicional como parte del plan básico:

**Agente IA de citas**
- Se sincroniza con Google Calendar o Microsoft Outlook mediante OAuth.
- La configuración del calendario es a nivel de dominio — representa la cuenta del negocio, no la de un usuario individual del sistema.
- El cliente configura sus horarios de trabajo. El agente los respeta al indicar disponibilidad y agendar citas.
- El agente puede tanto indicar disponibilidad como agendar citas directamente en el calendario.

**FAQ**
- El cliente sube documentos en formato PDF, DOC, HTML o texto plano.
- Los metadatos del documento (nombre, tipo, estado, fecha, dominio) se almacenan en PostgreSQL.
- El archivo original se almacena en AWS S3. PostgreSQL guarda la referencia (S3 key).
- Los embeddings generados del contenido se almacenan en una base de datos vectorial. PostgreSQL guarda la referencia al vector.
- PostgreSQL es la fuente de verdad. S3 y la base vectorial son almacenamientos derivados.

**Chatbot**
- Responde consultas usando la información del FAQ.
- Agenda citas usando el agente IA de citas.
- Opera en todos los canales activos del dominio (interfaz web por defecto, WhatsApp si está contratado).

**Reportes**
- Reportes de actividad de conversaciones con frecuencia diaria, semanal y mensual.

**Interfaz web**
- Canal de acceso al chatbot vía navegador web.
- Incluido por defecto en todos los dominios.

---

## 3. Addons por Dominio

Los addons son servicios opcionales que el cliente puede contratar por un precio adicional. Se gestionan por dominio, no por tenant.

### 3.1 Catálogo de addons

El catálogo de addons disponibles vive en base de datos (`addon_catalog`). El administrador del sistema gestiona qué addons existen, su nombre, descripción, precio actual y estado (activo/inactivo). El precio en el catálogo puede variar en el tiempo.

### 3.2 Contratación y snapshot de precio

Cuando un tenant contrata un addon para un dominio, se registra en `domain_addon` con un **snapshot del precio vigente al momento de la contratación**. Si el precio del catálogo cambia posteriormente, las contrataciones activas no se ven afectadas hasta su renovación.

### 3.3 Renovación automática

La contratación de addons es una suscripción recurrente mes a mes. Los addons activos al final de un período se renuevan automáticamente al inicio del siguiente con el precio del snapshot vigente en ese momento.

### 3.4 Cancelación de addons

Si el cliente decide cancelar un addon, el cambio no es inmediato. El addon permanece activo hasta el final del período en curso y se cancela al inicio del siguiente. Esto implica que un addon puede estar en estado **pendiente de cancelación** mientras sigue activo.

### 3.5 Addons disponibles

**WhatsApp**
- Permite usar el chatbot a través de WhatsApp Business.
- El número de WhatsApp asociado al dominio es **único a nivel global del sistema**. No puede haber dos dominios, del mismo tenant o de tenants distintos, con el mismo número.
- Tiene su propia tabla de configuración (`domain_whatsapp_config`) con las credenciales de la API de WhatsApp y el estado de verificación del número.

**Catálogo de productos/servicios**
- Permite al cliente subir un catálogo de sus productos o servicios para que el chatbot pueda consultarlo y responder preguntas al respecto.
- Cada producto tiene: nombre, descripción, precio y estado.
- El modelo es plano — no hay variantes (tallas, colores, etc.).
- Los productos se gestionan de forma independiente al FAQ.

---

## 4. Conversaciones — Reglas Completas

### 4.1 Definición de conversación

Una conversación es la comunicación continua entre el chatbot y un usuario en un canal (web o WhatsApp). El timeout de inactividad — el tiempo sin respuesta del usuario tras el cual la conversación se considera terminada — es un valor **configurable a nivel de sistema** por el administrador. El tenant no puede modificar este valor.

Si el usuario contacta nuevamente después del timeout, el sistema crea una nueva conversación. El canal es irrelevante para la definición: una sesión web y una sesión de WhatsApp son conversaciones independientes.

### 4.2 Bolsa base del plan

Cada suscripción activa tiene una cantidad de conversaciones mensuales incluidas. Este valor:

- Se define en el modelo `Plan` como `conversations_limit` (Integer).
- Al momento de suscribirse, se hace un **snapshot** de ese valor en `Subscription` como `conversations_limit`. Esto garantiza que si el plan cambia su límite, las suscripciones activas no se ven afectadas.
- Al inicio de cada período, el sistema crea un registro en `conversation_quota_base` usando el valor del snapshot en `Subscription`, no el valor actual del plan.
- La bolsa base **expira al final del período sin excepción**. No tiene rollover bajo ninguna circunstancia.
- La bolsa base es compartida entre todos los canales del dominio (web + WhatsApp).

### 4.3 Paquetes de conversaciones adicionales

El sistema tiene un catálogo de paquetes de conversaciones adicionales (`conversation_pack_catalog`) con distintas cantidades disponibles (ejemplo: 100, 200, 500 conversaciones). El catálogo vive en base de datos y el administrador gestiona qué paquetes existen, su cantidad y precio.

Cuando un tenant compra un paquete:
- Se cobra de forma **inmediata**.
- No forma parte de la suscripción recurrente — es una compra única.
- Se registra en `conversation_quota_pack` con un snapshot del precio y la cantidad vigentes al momento de la compra.
- El saldo disponible del paquete se descuenta a medida que se consumen conversaciones.

### 4.4 Rollover de conversaciones adicionales

Al cierre de cada período, el sistema calcula el rollover de cada paquete adicional con saldo pendiente:

- Solo migra el **50% de las conversaciones no usadas** de ese paquete.
- Ejemplo: paquete de 500 conversaciones, se usaron 250, no usadas = 250, migran 125.
- Las conversaciones migradas se acumulan sin una fecha de vencimiento fija, pero están sujetas a la regla de antigüedad máxima de 6 meses (ver sección 4.5).
- La bolsa base del plan **nunca tiene rollover**.

### 4.5 Límite de antigüedad — 6 meses

Al inicio de cada período, el sistema evalúa los registros de `conversation_quota_pack` con origen en períodos anteriores. Los registros cuyo mes de origen tiene más de 6 meses de antigüedad y que aún tienen saldo pendiente son **eliminados**. Si el saldo de ese registro ya es cero, no hay nada que eliminar.

Ejemplo: conversaciones acumuladas en enero, si en agosto (7 meses después) aún tienen saldo positivo, ese saldo se elimina al inicio del período de agosto.

### 4.6 Orden de consumo

Cuando se inicia una conversación, el sistema descuenta en este orden estricto:

1. **Bolsa base del período actual** (`conversation_quota_base`) — se consume primero siempre.
2. **Paquetes adicionales acumulados de períodos anteriores** (`conversation_quota_pack` con origen en meses previos) — ordenados de más antiguo a más reciente para minimizar pérdidas por vencimiento.
3. **Paquetes adicionales comprados en el período actual** (`conversation_quota_pack` con origen en el mes en curso) — se consumen al último.

Este orden aplica sin excepción. Si la bolsa base tiene saldo, se descuenta de ahí aunque haya paquetes adicionales disponibles.

### 4.7 Bloqueo por límite

Cuando el tenant agota todas las fuentes de conversaciones disponibles (base + adicionales acumuladas + adicionales del período), el sistema bloquea nuevas conversaciones. No hay cobro por exceso (overage). El sistema debe indicar al cliente que ha alcanzado su límite e invitarlo a comprar conversaciones adicionales.

---

## 5. Alertas de Consumo

### 5.1 Porcentajes de alerta

Los porcentajes a los que se disparan las alertas son **configurables a nivel de sistema** por el administrador. El tenant no puede modificarlos. Se almacenan en `system_config`.

### 5.2 Destinatarios

Cada tenant configura su propia lista de destinatarios de alertas. Las restricciones son:

- Solo pueden incluirse correos de **usuarios que pertenezcan al tenant** — no se permiten emails externos al sistema.
- La lista es independiente de los roles (`owner`, `admin`, `member`). Un `member` puede estar en la lista y el `owner` puede no estarlo si así lo configura el tenant.
- La lista se gestiona en la tabla `alert_recipient`, que relaciona tenant con usuario del tenant.

### 5.3 Mecanismo de envío

Las alertas se envían por email a todos los destinatarios configurados cuando el consumo de conversaciones alcanza un porcentaje definido en `system_config`. El sistema debe evitar enviar la misma alerta múltiples veces en el mismo período para el mismo porcentaje.

---

## 6. Cambios al Modelo de Datos Existente

### 6.1 Modelos a deprecar

**`PlanLimits`** — Esta tabla y su lógica asociada quedan obsoletas. El único límite relevante ahora es el de conversaciones, que tiene su propio modelo. La tabla puede mantenerse en base de datos por historial pero no debe usarse en código nuevo. La relación `Plan.limits` y el enum `ResourceKey` pierden relevancia.

### 6.2 Modelos a modificar

**`Plan`** — Se agrega el campo:
- `conversations_limit` (Integer, not null) — cantidad de conversaciones incluidas por período. Actualmente se plantean 1000, pero es configurable en base de datos.

**`Subscription`** — Se agrega el campo:
- `conversations_limit` (Integer, not null) — snapshot del valor de `Plan.conversations_limit` al momento de la suscripción. Este es el valor que se usa para crear `conversation_quota_base` en cada renovación, no el valor actual del plan.
- `price` (Float, not null) — snapshot del precio del plan al momento de la suscripción. Confirmar si ya existe; si no, agregarlo para mantener consistencia con el patrón de snapshot.

**`TenantDomains`** — Se convierte en la entidad central de servicios. No requiere cambios estructurales en sus campos actuales, pero se le agregan las relaciones hacia las nuevas tablas de configuración y servicios por dominio.

### 6.3 Tablas nuevas

#### Catálogos globales (administrados por el sistema)

**`addon_catalog`**
- `id` — PK
- `name` — nombre interno del addon (ej. `whatsapp`, `product_catalog`)
- `display_name` — nombre visible al cliente
- `description` — descripción del addon
- `price` — precio actual (Float)
- `currency` — moneda
- `status` — activo/inactivo (usar `AddonStatus` enum)
- `created_at`, `updated_at`

**`conversation_pack_catalog`**
- `id` — PK
- `name` — nombre del paquete (ej. "Paquete 500")
- `quantity` — cantidad de conversaciones que incluye (Integer)
- `price` — precio actual (Float)
- `currency` — moneda
- `status` — activo/inactivo
- `created_at`, `updated_at`

**`system_config`**
- `id` — PK
- `key` — clave de configuración (String, unique) — ej. `conversation_timeout_minutes`, `alert_threshold_1`, `alert_threshold_2`
- `value` — valor (String)
- `description` — descripción del parámetro
- `created_at`, `updated_at`

#### Por tenant

**`conversation_quota_base`**
- `id` — PK
- `tenant_id` — FK a `tenants`
- `domain_id` — FK a `tenant_domains`
- `subscription_id` — FK a `subscriptions`
- `quantity` — cantidad total de conversaciones del período (snapshot de `Subscription.conversations_limit`)
- `used` — conversaciones consumidas de esta bolsa (Integer, default 0)
- `period_start` — inicio del período (DateTime)
- `period_end` — fin del período (DateTime)
- `created_at`, `updated_at`

**`conversation_quota_pack`**
- `id` — PK
- `tenant_id` — FK a `tenants`
- `domain_id` — FK a `tenant_domains`
- `pack_catalog_id` — FK a `conversation_pack_catalog`
- `quantity_snapshot` — cantidad del paquete al momento de la compra (Integer)
- `price_snapshot` — precio pagado (Float)
- `currency_snapshot` — moneda al momento de la compra
- `balance` — saldo de conversaciones disponibles (Integer)
- `origin_period` — mes/año de origen del paquete (Date — primer día del mes de compra). Usado para aplicar la regla de 6 meses y el orden de consumo.
- `is_rollover` — indica si este registro es producto de un rollover de un período anterior (Boolean)
- `purchased_at` — fecha y hora de la compra (DateTime)
- `created_at`, `updated_at`

**`alert_recipient`**
- `id` — PK
- `tenant_id` — FK a `tenants`
- `user_id` — FK a `users`. Solo usuarios que pertenezcan al tenant.
- `created_at`, `updated_at`
- Constraint unique: `(tenant_id, user_id)`

#### Por dominio

**`domain_addon`**
- `id` — PK
- `domain_id` — FK a `tenant_domains`
- `addon_catalog_id` — FK a `addon_catalog`
- `price_snapshot` — precio al momento de la contratación (Float)
- `currency_snapshot` — moneda al momento de la contratación
- `status` — estado del addon: `active`, `pending_cancellation` (usar `DomainAddonStatus` enum)
- `period_start` — inicio del período actual (DateTime)
- `period_end` — fin del período actual (DateTime)
- `created_at`, `updated_at`
- Constraint unique: `(domain_id, addon_catalog_id)` — un dominio no puede tener el mismo addon dos veces activo

**`domain_whatsapp_config`**
- `id` — PK
- `domain_id` — FK a `tenant_domains`, unique
- `phone_number` — número de WhatsApp (String, **unique global** — constraint a nivel de tabla)
- `waba_id` — WhatsApp Business Account ID
- `access_token_hash` — token de acceso cifrado
- `webhook_verify_token` — token de verificación del webhook
- `status` — estado de verificación (usar `WhatsappConfigStatus` enum: `pending`, `verified`, `failed`)
- `verified_at` — fecha de verificación (DateTime, nullable)
- `created_at`, `updated_at`

**`domain_calendar_config`**
- `id` — PK
- `domain_id` — FK a `tenant_domains`, unique
- `provider` — proveedor del calendario (usar `CalendarProvider` enum: `google`, `outlook`)
- `account_email` — email de la cuenta del calendario del negocio
- `access_token_encrypted` — token de acceso OAuth cifrado
- `refresh_token_encrypted` — refresh token OAuth cifrado
- `token_expires_at` — fecha de expiración del access token (DateTime)
- `working_hours` — horarios de trabajo en formato JSON (Text) — estructura: días de la semana con rangos de hora de inicio y fin
- `timezone` — zona horaria del calendario (String)
- `status` — estado de la conexión (usar `CalendarConfigStatus` enum: `connected`, `disconnected`, `error`)
- `created_at`, `updated_at`

**`domain_faq_document`**
- `id` — PK
- `domain_id` — FK a `tenant_domains`
- `name` — nombre del documento
- `file_type` — tipo de archivo (usar `FaqDocumentType` enum: `pdf`, `doc`, `html`, `plain_text`)
- `s3_key` — referencia al archivo en S3 (String)
- `vector_id` — referencia al vector en la base vectorial (String, nullable — puede no estar procesado aún)
- `status` — estado del documento (usar `FaqDocumentStatus` enum: `pending`, `processing`, `active`, `error`)
- `file_size_bytes` — tamaño del archivo en bytes (Integer)
- `uploaded_by_user_id` — FK a `users`
- `processed_at` — fecha en que fue procesado e indexado (DateTime, nullable)
- `created_at`, `updated_at`

**`domain_product_catalog`**
- `id` — PK
- `domain_id` — FK a `tenant_domains`
- `name` — nombre del producto/servicio
- `description` — descripción (Text)
- `price` — precio (Float, nullable — puede no tener precio público)
- `currency` — moneda (nullable)
- `status` — activo/inactivo (usar `ProductStatus` enum)
- `created_by_user_id` — FK a `users`
- `created_at`, `updated_at`

**`conversation_session`**
- `id` — PK
- `domain_id` — FK a `tenant_domains`
- `channel` — canal de la conversación (usar `ConversationChannel` enum: `web`, `whatsapp`)
- `external_id` — identificador externo del usuario en el canal (String, nullable — ej. número de teléfono en WhatsApp, session id en web)
- `started_at` — inicio de la conversación (DateTime)
- `ended_at` — fin de la conversación (DateTime, nullable — null si aún activa)
- `quota_base_id` — FK a `conversation_quota_base`, nullable — indica si se descontó de la bolsa base
- `quota_pack_id` — FK a `conversation_quota_pack`, nullable — indica si se descontó de un paquete adicional
- `status` — estado (usar `ConversationStatus` enum: `active`, `ended`, `blocked`)
- `created_at`, `updated_at`

---

## 7. Enums Nuevos Requeridos

Los siguientes enums deben agregarse a `enums.py`:

- `AddonStatus` — `active`, `inactive`
- `DomainAddonStatus` — `active`, `pending_cancellation`
- `WhatsappConfigStatus` — `pending`, `verified`, `failed`
- `CalendarProvider` — `google`, `outlook`
- `CalendarConfigStatus` — `connected`, `disconnected`, `error`
- `FaqDocumentType` — `pdf`, `doc`, `html`, `plain_text`
- `FaqDocumentStatus` — `pending`, `processing`, `active`, `error`
- `ProductStatus` — `active`, `inactive`
- `ConversationChannel` — `web`, `whatsapp`
- `ConversationStatus` — `active`, `ended`, `blocked`

---

## 8. Procesos de Negocio Periódicos

Los siguientes procesos deben ejecutarse al inicio de cada período de facturación:

### 8.1 Creación de bolsa base
Al renovar una suscripción, crear un registro en `conversation_quota_base` con `quantity` igual a `Subscription.conversations_limit` del período en curso.

### 8.2 Rollover de paquetes adicionales
Para cada `conversation_quota_pack` con `balance > 0` del período anterior:
- Calcular el 50% del saldo pendiente (redondeo hacia abajo).
- Crear un nuevo registro en `conversation_quota_pack` con ese saldo, `is_rollover = true` y `origin_period` igual al mes anterior.

### 8.3 Purga por antigüedad
Para cada `conversation_quota_pack` donde `origin_period` tiene más de 6 meses de antigüedad y `balance > 0`, eliminar o marcar como expirado ese registro.

### 8.4 Renovación de addons
Para cada `domain_addon` con `status = active` al final del período, crear el registro del nuevo período con snapshot del precio actual del catálogo. Para los que tengan `status = pending_cancellation`, no renovar.

---

## 9. Infraestructura Adicional Requerida

- **AWS S3** — almacenamiento de archivos FAQ originales. Ya en uso en el proyecto (CloudWatch confirma AWS como proveedor).
- **Base de datos vectorial** — almacenamiento de embeddings de documentos FAQ. La elección del proveedor (Pinecone, pgvector, Weaviate u otro) queda pendiente de decisión.
- **WhatsApp Business API** — integración para el canal WhatsApp.
- **Google Calendar API** — integración OAuth para el agente de citas con Google.
- **Microsoft Graph API** — integración OAuth para el agente de citas con Outlook.

---

## 10. Lo que NO cambia

- La arquitectura en capas (controller → service → repository) se mantiene sin modificaciones.
- El patrón de suscripción con snapshot de precio en `Subscription` se mantiene y se extiende a `conversations_limit`.
- El modelo de roles y permisos (`Role`, `Permission`, `Modules`) no se toca.
- El modelo de usuarios y tenants (`User`, `Tenant`, `TenantUser`) no se toca.
- Todas las convenciones de `CLAUDE.md` aplican sin excepción al código nuevo.
