import logging

from flask import Blueprint, jsonify

logger = logging.getLogger(__name__)

health_bp = Blueprint("health", __name__)


@health_bp.route("/", methods=["GET"])
def health_check():
    try:
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        logger.exception(e, exc_info=True)
        raise
