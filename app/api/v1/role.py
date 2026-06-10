import logging

from flask import Blueprint, jsonify, request

from ...modules.exceptions.base_exceptions import InvalidBodyException
from ...modules.schemas.role_schema import AssignPermissionsRequest, RoleCreate, RoleUpdate
from ...modules.services.role_service import RoleService
from app.utils.utils import can
logger = logging.getLogger(__name__)

role_bp = Blueprint("roles", __name__)
role_service = RoleService()


@role_bp.route("/", methods=["POST"])
@can("system_roles.create")
def create_role():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = RoleCreate(**body)
        result = role_service.create(data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 201}), 201
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@role_bp.route("/", methods=["GET"])
@can("system_roles.read")
def list_roles():
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = role_service.get_all(page, page_size)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@role_bp.route("/<int:role_id>", methods=["GET"])
@can("system_roles.read")
def get_role(role_id: int):
    try:
        result = role_service.get_by_id(role_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@role_bp.route("/<int:role_id>", methods=["PUT"])
@can("system_roles.update")
def update_role(role_id: int):
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = RoleUpdate(**body)
        result = role_service.update(role_id, data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@role_bp.route("/<int:role_id>", methods=["DELETE"])
@can("system_roles.delete")
def delete_role(role_id: int):
    try:
        role_service.delete(role_id)
        return "", 204
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@role_bp.route("/permissions", methods=["POST"])
@can("system_roles.update")
def assign_permissions():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = AssignPermissionsRequest(**body)
        result = role_service.assign_permissions(data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise

@role_bp.route("/permissions", methods=["GET"])
@can("system_roles.read")
def get_role_permissions():
    try:
        q = request.args.get("q", "").strip()
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        get_roles_with_permissions = role_service.get_roles_with_permissions(q, page, page_size)
        return jsonify({"data": get_roles_with_permissions.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise
