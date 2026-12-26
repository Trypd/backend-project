from flask import Blueprint, jsonify

bp = Blueprint("main", __name__)


@bp.get("/ping")
def ping():
    return "ok"


@bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200
