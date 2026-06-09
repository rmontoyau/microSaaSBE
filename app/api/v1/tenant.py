import logging

from flask import Blueprint, jsonify, request

from ...modules.exceptions.base_exceptions import InvalidBodyException
from ...modules.schemas.tenant_schema import TenantUpdate, TenantWithOwnerCreate,TenantActivationRequest
from ...modules.schemas.user_schema import UserCreate, UserUpdate
from ...modules.services.tenant_service import TenantService
from ...modules.services.user_service import UserService

logger = logging.getLogger(__name__)

tenant_bp = Blueprint("tenant", __name__)
tenant_service = TenantService()
user_service = UserService()


def _get_tenant_id_from_header() -> int:
    """Read and validate tenant_id header. Raise InvalidBodyException if missing or not an int."""
    raw = request.headers.get("tenant_id")

    if raw is None or not str(raw).strip():
        raise InvalidBodyException("Header tenant_id es requerido")

    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise InvalidBodyException("Header tenant_id debe ser un entero") from exc


@tenant_bp.route("/", methods=["POST"])
def create_tenant():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = TenantWithOwnerCreate(**body)
        result = tenant_service.create(data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 201}), 201
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise

@tenant_bp.route("/activate/<string:tenant_uuid>/<string:token>", methods=["PUT"])
def activate_tenant(tenant_uuid: str, token: str):
    try:
        data = TenantActivationRequest(token=token, tenant_uuid=tenant_uuid)
        result = tenant_service.activate(data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise

@tenant_bp.route("/", methods=["GET"])
def list_tenants():
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = tenant_service.get_all(page, page_size)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/search", methods=["GET"])
def search_tenants():
    try:
        q = request.args.get("q", "").strip()
        if not q:
            raise InvalidBodyException("Parámetro q es requerido")
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = tenant_service.search(q, page, page_size)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/<string:tenant_uuid>/users", methods=["GET"])
def list_tenant_users(tenant_uuid: str):
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = user_service.get_all(page, page_size, tenant_uuid=tenant_uuid)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/<string:tenant_uuid>/users/search", methods=["GET"])
def search_tenant_users(tenant_uuid: str):
    try:
        q = request.args.get("q", "").strip()
        if not q:
            raise InvalidBodyException("Parámetro q es requerido")
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = user_service.search(q, page, page_size, tenant_uuid=tenant_uuid)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise

@tenant_bp.route("/users", methods=["POST"])
def create_tenant_user():
    try:
        tenant_id = _get_tenant_id_from_header()
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = UserCreate(**body)
        result = tenant_service.create_tenant_user(data, tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 201}), 201
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise

@tenant_bp.route("/users/<int:user_id>", methods=["GET"])
def get_tenant_user(user_id: int):
    try:
        tenant_id = _get_tenant_id_from_header()
        result = user_service.get_by_id(user_id, tenant_id=tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/users/<int:user_id>", methods=["PATCH"])
def update_tenant_user(user_id: int):
    try:
        tenant_id = _get_tenant_id_from_header()
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = UserUpdate(**body)
        result = user_service.update(user_id, data, tenant_id=tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/<int:tenant_id>", methods=["GET"])
def get_tenant(tenant_id: int):
    try:
        result = tenant_service.get_by_id(tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/", methods=["PATCH"])
def update_tenant():
    try:
        tenant_id = _get_tenant_id_from_header()
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = TenantUpdate(**body)
        result = tenant_service.update(tenant_id, data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise
