from flask import Blueprint, request, jsonify
from pydantic import ValidationError
import traceback

tenant_bp = Blueprint("tenant", __name__)
