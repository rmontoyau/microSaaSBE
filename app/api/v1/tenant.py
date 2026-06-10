import logging

from flask import Blueprint, jsonify, request, g

from ...modules.exceptions.base_exceptions import InvalidBodyException
from ...modules.schemas.tenant_schema import TenantUpdate, TenantWithOwnerCreate,TenantActivationRequest
from ...modules.schemas.user_schema import UserCreate, UserUpdate
from ...modules.services.tenant_service import TenantService
from ...modules.services.user_service import UserService
from app.utils.utils import can
logger = logging.getLogger(__name__)

tenant_bp = Blueprint("tenant", __name__)
tenant_service = TenantService()
user_service = UserService()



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
@can("system_tenant.read")
def list_tenants():

    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = tenant_service.get_all(page, page_size)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/me", methods=["GET"])        
@can("tenant.read")
def get_me():
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
        result = tenant_service.get_by_id(tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise

@tenant_bp.route("/search", methods=["GET"])
@can("tenant.read")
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


@tenant_bp.route("/users", methods=["GET"])
@can("tenant_users.read")
def list_tenant_users():
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = user_service.get_all(page, page_size, tenant_id=tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/users/search", methods=["GET"])
@can("tenant_users.read")
def search_tenant_users():
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
        q = request.args.get("q", "").strip()
        if not q:
            raise InvalidBodyException("Parámetro q es requerido")
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = user_service.search(q, page, page_size, tenant_id=tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise

@tenant_bp.route("/users", methods=["POST"])
@can("tenant_users.create")
def create_tenant_user():
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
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
@can("tenant_users.read")
def get_tenant_user(user_id: int):
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
        result = user_service.get_by_id(user_id, tenant_id=tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/users/<int:user_id>", methods=["PATCH"])
@can("tenant_users.update")
def update_tenant_user(user_id: int):
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = UserUpdate(**body)
        result = user_service.update(user_id, data, tenant_id=tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/me", methods=["GET"])
@can("tenant.read")
def get_tenant():
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
        result = tenant_service.get_by_id(tenant_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@tenant_bp.route("/", methods=["PATCH"])
@can("tenant.update")
def update_tenant():
    try:
        tenant_id = g.user.tenant_id
        if tenant_id is None:
            raise InvalidBodyException("Header tenant_id es requerido")
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = TenantUpdate(**body)
        result = tenant_service.update(tenant_id, data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise
