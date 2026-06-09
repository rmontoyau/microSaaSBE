import logging

from flask import Flask, jsonify
from pydantic import ValidationError


from ..modules.exceptions.base_exceptions import (
    BadRequestException,
    ConflictException,
    HeaderNotFoundException,
    InvalidBodyException,
    NotFoundException,
)
from ..modules.exceptions.module_exceptions import ModuleAlreadyExistsException, ModuleNotFoundException
from ..modules.exceptions.plan_exceptions import (
    InvalidBillingCycleException,
    InvalidLimitKeyException,
    InvalidLimitPeriodException,
    PlanInactiveException,
    PlanNameAlreadyExistsException,
    PlanNotFoundException,
)
from ..modules.exceptions.role_exceptions import RoleAlreadyExistsException, RoleNotFoundException
from ..modules.exceptions.tenant_exceptions import (
    TenantAlreadyExistsException,
    TenantCreationException,
    TenantNotFoundException,
)
from ..modules.exceptions.user_exceptions import (
    ForbiddenResourceException,
    UserAlreadyExistsException,
    UserCreationException,
    UserNotFoundException,
)

logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(TenantNotFoundException)
    def handle_tenant_not_found(e: TenantNotFoundException):
        logger.error("Recurso no encontrado: %s", str(e))
        return jsonify({"error": str(e), "code": "TENANT_NOT_FOUND", "status": 404}), 404

    @app.errorhandler(TenantAlreadyExistsException)
    def handle_tenant_already_exists(e: TenantAlreadyExistsException):
        logger.warning("Conflicto de recurso: %s", str(e))
        return jsonify({"error": str(e), "code": "TENANT_ALREADY_EXISTS", "status": 409}), 409

    @app.errorhandler(TenantCreationException)
    def handle_tenant_creation_error(e: TenantCreationException):
        logger.error("Error en creación de tenant: %s", str(e))
        return jsonify({"error": str(e), "code": "TENANT_CREATION_ERROR", "status": 500}), 500

    @app.errorhandler(UserNotFoundException)
    def handle_user_not_found(e: UserNotFoundException):
        logger.error("Recurso no encontrado: %s", str(e))
        return jsonify({"error": str(e), "code": "USER_NOT_FOUND", "status": 404}), 404

    @app.errorhandler(UserAlreadyExistsException)
    def handle_user_already_exists(e: UserAlreadyExistsException):
        logger.warning("Conflicto de recurso: %s", str(e))
        return jsonify({"error": str(e), "code": "USER_ALREADY_EXISTS", "status": 409}), 409

    @app.errorhandler(UserCreationException)
    def handle_user_creation_error(e: UserCreationException):
        logger.error("Error en creación de usuario: %s", str(e))
        return jsonify({"error": str(e), "code": "USER_CREATION_ERROR", "status": 500}), 500

    @app.errorhandler(ForbiddenResourceException)
    def handle_forbidden_resource(e: ForbiddenResourceException):
        logger.warning("Acceso denegado: %s", str(e))
        return jsonify({"error": str(e), "code": "FORBIDDEN_RESOURCE", "status": 403}), 403

    @app.errorhandler(HeaderNotFoundException)
    def handle_header_not_found(e: HeaderNotFoundException):
        logger.warning("Header requerido ausente: %s", str(e))
        return jsonify({"error": str(e), "code": "HEADER_NOT_FOUND", "status": 400}), 400

    @app.errorhandler(InvalidBodyException)
    def handle_invalid_body(e: InvalidBodyException):
        logger.warning("Body inválido: %s", str(e))
        return jsonify({"error": str(e), "code": "INVALID_BODY", "status": 400}), 400

    @app.errorhandler(ModuleNotFoundException)
    def handle_module_not_found(e: ModuleNotFoundException):
        logger.error("Módulo no encontrado: %s", str(e))
        return jsonify({"error": str(e), "code": "MODULE_NOT_FOUND", "status": 404}), 404

    @app.errorhandler(ModuleAlreadyExistsException)
    def handle_module_already_exists(e: ModuleAlreadyExistsException):
        logger.warning("Conflicto de módulo: %s", str(e))
        return jsonify({"error": str(e), "code": "MODULE_ALREADY_EXISTS", "status": 409}), 409

    @app.errorhandler(PlanNotFoundException)
    def handle_plan_not_found(e: PlanNotFoundException):
        return jsonify({"error": "Plan no encontrado", "code": "PLAN_NOT_FOUND", "status": 404}), 404

    @app.errorhandler(PlanNameAlreadyExistsException)
    def handle_plan_name_already_exists(e: PlanNameAlreadyExistsException):
        return jsonify({"error": "Ya existe un plan con ese nombre", "code": "PLAN_NAME_ALREADY_EXISTS", "status": 409}), 409

    @app.errorhandler(PlanInactiveException)
    def handle_plan_inactive(e: PlanInactiveException):
        return jsonify({"error": "El plan está inactivo y no puede modificarse", "code": "PLAN_INACTIVE", "status": 422}), 422

    @app.errorhandler(InvalidLimitKeyException)
    def handle_invalid_limit_key(e: InvalidLimitKeyException):
        return jsonify({"error": "limit_key inválido", "code": "INVALID_LIMIT_KEY", "status": 400}), 400

    @app.errorhandler(InvalidLimitPeriodException)
    def handle_invalid_limit_period(e: InvalidLimitPeriodException):
        return jsonify({"error": "limit_period inválido", "code": "INVALID_LIMIT_PERIOD", "status": 400}), 400

    @app.errorhandler(InvalidBillingCycleException)
    def handle_invalid_billing_cycle(e: InvalidBillingCycleException):
        return jsonify({"error": "billing_cycle inválido", "code": "INVALID_BILLING_CYCLE", "status": 400}), 400

    @app.errorhandler(NotFoundException)
    def handle_not_found(e: NotFoundException):
        return jsonify({"error": "Recurso no encontrado", "code": "NOT_FOUND", "status": 404}), 404

    @app.errorhandler(ConflictException)
    def handle_conflict(e: ConflictException):
        return jsonify({"error": "Conflicto de recurso", "code": "CONFLICT", "status": 409}), 409

    @app.errorhandler(BadRequestException)
    def handle_bad_request(e: BadRequestException):
        return jsonify({"error": "Petición inválida", "code": "BAD_REQUEST", "status": 400}), 400

    @app.errorhandler(RoleNotFoundException)
    def handle_role_not_found(e: RoleNotFoundException):
        logger.error("Rol no encontrado: %s", str(e))
        return jsonify({"error": str(e), "code": "ROLE_NOT_FOUND", "status": 404}), 404

    @app.errorhandler(RoleAlreadyExistsException)
    def handle_role_already_exists(e: RoleAlreadyExistsException):
        logger.warning("Conflicto de rol: %s", str(e))
        return jsonify({"error": str(e), "code": "ROLE_ALREADY_EXISTS", "status": 409}), 409

    @app.errorhandler(TokenExpiredException)
    def handle_token_expired(e: TokenExpiredException):
        return jsonify({"error": "Token expirado", "code": "TOKEN_EXPIRED", "status": 401}), 401

    @app.errorhandler(TokenInvalidException)
    def handle_token_invalid(e: TokenInvalidException):
        return jsonify({"error": "Token inválido", "code": "TOKEN_INVALID", "status": 401}), 401

    @app.errorhandler(MissingTokenException)
    def handle_missing_token(e: MissingTokenException):
        return jsonify({"error": "Token de autenticación requerido", "code": "MISSING_TOKEN", "status": 401}), 401

    @app.errorhandler(UserNotActiveException)
    def handle_user_not_active(e: UserNotActiveException):
        return jsonify({"error": "Usuario inactivo o suspendido", "code": "USER_NOT_ACTIVE", "status": 403}), 403

    @app.errorhandler(ValidationError)
    def handle_validation_error(e: ValidationError):
        logger.warning("Error de validación: %s", str(e))
        return jsonify({"error": str(e), "code": "VALIDATION_ERROR", "status": 400}), 400

    @app.errorhandler(Exception)
    def handle_unexpected_error(e: Exception):
        logger.exception(e, exc_info=True)
        return jsonify({"error": str(e), "code": "INTERNAL_ERROR", "status": 500}), 500
