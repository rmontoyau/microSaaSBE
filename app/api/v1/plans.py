import logging

from flask import Blueprint, jsonify, request

from ...modules.exceptions.base_exceptions import InvalidBodyException
from ...modules.schemas.plan_schemas import (
    AssignPlanLimitsRequest,
    PlanCreateRequest,
    PlanUpdateRequest,
)
from ...modules.services.plan_service import PlanService
from app.utils.utils import can
logger = logging.getLogger(__name__)

plans_bp = Blueprint("plans", __name__)
plan_service = PlanService()


@plans_bp.route("/search", methods=["GET"])
def search_plans():
    try:
        q = request.args.get("q", "").strip()
        if not q:
            raise InvalidBodyException("El parámetro 'q' es requerido y no puede estar vacío")
        include_all = request.args.get("include_all", "false").lower() == "true"
        results = plan_service.search_plans(q=q, include_all=include_all)
        return jsonify({
            "data": [r.model_dump() for r in results],
            "message": "Plans search completed successfully",
            "status": 200,
        }), 200
    except Exception as e:
        logger.exception("Error en GET /api/v1/plans/search")
        raise


@plans_bp.route("/", methods=["GET"])
@can("system_plans.read")
def list_plans():
    try:
        include_all = request.args.get("include_all", "false").lower() == "true"
        results = plan_service.list_plans(include_all=include_all)
        return jsonify({
            "data": [r.model_dump() for r in results],
            "message": "Plans retrieved successfully",
            "status": 200,
        }), 200
    except Exception as e:
        logger.exception("Error en GET /api/v1/plans/")
        raise


@plans_bp.route("/", methods=["POST"])
def create_plan():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = PlanCreateRequest(**body)
        result = plan_service.create_plan(data)
        return jsonify({
            "data": result.model_dump(),
            "message": "Plan created successfully",
            "status": 201,
        }), 201
    except Exception as e:
        logger.exception("Error en POST /api/v1/plans/")
        raise


@plans_bp.route("/limits", methods=["POST"])
def assign_limits():
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = AssignPlanLimitsRequest(**body)
        result = plan_service.assign_limits(data)
        return jsonify({
            "data": result.model_dump(),
            "message": "Plan limits assigned successfully",
            "status": 200,
        }), 200
    except Exception as e:
        logger.exception("Error en POST /api/v1/plans/limits")
        raise


@plans_bp.route("/<plan_uuid>", methods=["GET"])
def get_plan(plan_uuid: str):
    try:
        result = plan_service.get_plan(plan_uuid)
        return jsonify({
            "data": result.model_dump(),
            "message": "Plan retrieved successfully",
            "status": 200,
        }), 200
    except Exception as e:
        logger.exception("Error en GET /api/v1/plans/<plan_uuid>")
        raise


@plans_bp.route("/<plan_uuid>", methods=["PUT"])
def update_plan(plan_uuid: str):
    try:
        body = request.get_json(silent=True)
        if body is None:
            raise InvalidBodyException("Body ausente o no es JSON válido")
        data = PlanUpdateRequest(**body)
        result = plan_service.update_plan(plan_uuid, data)
        return jsonify({
            "data": result.model_dump(),
            "message": "Plan updated successfully",
            "status": 200,
        }), 200
    except Exception as e:
        logger.exception("Error en PUT /api/v1/plans/<plan_uuid>")
        raise


@plans_bp.route("/<plan_uuid>", methods=["DELETE"])
def delete_plan(plan_uuid: str):
    try:
        result = plan_service.delete_plan(plan_uuid)
        return jsonify({
            "data": result.model_dump(),
            "message": "Plan deactivated successfully",
            "status": 200,
        }), 200
    except Exception as e:
        logger.exception("Error en DELETE /api/v1/plans/<plan_uuid>")
        raise
