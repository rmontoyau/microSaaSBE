import logging

from flask import Blueprint, jsonify, request

from exceptions.base_exceptions import InvalidBodyException
from schemas.user_schema import UserCreate, UserUpdate
from services.user_service import UserService

logger = logging.getLogger(__name__)

users_bp = Blueprint("users", __name__)
user_service = UserService()


@users_bp.route("/", methods=["POST"])
def create_system_user():
    body = request.get_json(silent=True)
    if body is None:
        raise InvalidBodyException("Body ausente o no es JSON válido")
    data = UserCreate(**body)
    result = user_service.create_system_user(data)
    return jsonify({"data": result.model_dump(), "message": "success", "status": 201}), 201


@users_bp.route("/", methods=["GET"])
def list_system_users():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))
    result = user_service.get_all(page, page_size, tenant_id=None)
    return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200


@users_bp.route("/search", methods=["GET"])
def search_system_users():
    q = request.args.get("q", "").strip()
    if not q:
        raise InvalidBodyException("Parámetro q es requerido")
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))
    result = user_service.search(q, page, page_size, tenant_id=None)
    return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200


@users_bp.route("/<int:user_id>", methods=["GET"])
def get_system_user(user_id: int):
    result = user_service.get_by_id(user_id, tenant_id=None)
    return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200


@users_bp.route("/<int:user_id>", methods=["PATCH"])
def update_system_user(user_id: int):
    body = request.get_json(silent=True)
    if body is None:
        raise InvalidBodyException("Body ausente o no es JSON válido")
    data = UserUpdate(**body)
    result = user_service.update(user_id, data, tenant_id=None)
    return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
