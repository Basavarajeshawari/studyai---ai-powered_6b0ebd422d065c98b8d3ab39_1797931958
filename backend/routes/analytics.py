"""Learning analytics endpoints."""

from flask import Blueprint, current_app, jsonify, request
from services.storage_service import StorageError

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.route("", methods=["GET"])
def get_analytics():
    """Return progress metrics, score trends, quiz history, and weak topics."""
    storage = current_app.extensions["storage_service"]
    material_id = request.args.get("material_id") or None
    try:
        data = storage.get_analytics(material_id=material_id)
        return jsonify(data), 200
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500
