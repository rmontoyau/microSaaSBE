from flask import Blueprint, request, jsonify
from pydantic import ValidationError
import traceback
health_bp = Blueprint("health", __name__)

@health_bp.route("/", methods=["GET"])
def health_check():
    try:
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500
