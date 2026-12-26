from flask import Blueprint, g, jsonify

from ..auth.decorators import jwt_required

bp = Blueprint("main", __name__)


@bp.get("/ping")
def ping():
    return "ok"


@bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@bp.get("/admin/ping")
@jwt_required
def admin_ping():
    if g.current_role != "admin":
        return jsonify({"error": {"code": "FORBIDDEN", "message": "admin role required"}}), 403
    return jsonify({"pong": "admin", "user_id": g.current_user_id}), 200
