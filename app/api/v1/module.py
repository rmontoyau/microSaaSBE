import logging

from flask import Blueprint, jsonify, request

from ...modules.exceptions.base_exceptions import InvalidBodyException
from ...modules.schemas.module_schema import ModuleCreate, ModuleUpdate
from ...modules.services.module_service import ModuleService
from app.utils.utils import can
logger = logging.getLogger(__name__)

module_bp = Blueprint("modules", __name__)
module_service = ModuleService()


@module_bp.route("/", methods=["POST"])
@can("system_modules.create")
def create_module():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = ModuleCreate(**body)
        result = module_service.create(data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 201}), 201
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@module_bp.route("/", methods=["GET"])
@can("system_modules.read")
def list_modules():
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = module_service.get_all(page, page_size)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@module_bp.route("/search", methods=["GET"])
@can("system_modules.read")
def search_modules():
    try:
        q = request.args.get("q", "").strip()
        if not q:
            raise InvalidBodyException("Parámetro q es requerido")
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        result = module_service.search(q, page, page_size)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@module_bp.route("/<int:module_id>", methods=["GET"])
@can("system_modules.read")
def get_module(module_id: int):
    try:
        result = module_service.get_by_id(module_id)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@module_bp.route("/<int:module_id>", methods=["PUT"])
@can("system_modules.update")
def update_module(module_id: int):
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = ModuleUpdate(**body)
        result = module_service.update(module_id, data)
        return jsonify({"data": result.model_dump(), "message": "success", "status": 200}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise


@module_bp.route("/<int:module_id>", methods=["DELETE"])
@can("system_modules.delete")
def delete_module(module_id: int):
    try:
        module_service.delete(module_id)
        return "", 204
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise
