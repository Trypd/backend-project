import re
from datetime import datetime, timedelta, timezone

import jwt

from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from ..extensions import db
from ..models import User
from ..errors import _error
from .decorators import jwt_required

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error(
            "VALIDATION_ERROR",
            "request body must be a JSON object",
            400,
            fields={"body": ["must be a JSON object"]},
        )

    field_errors = {}

    email_raw = data.get("email")
    if email_raw is None or not isinstance(email_raw, str):
        field_errors.setdefault("email", []).append("email is required and must be a string")
    else:
        email = email_raw.strip().lower()
        if not EMAIL_RE.match(email):
            field_errors.setdefault("email", []).append("email format is invalid")

    password = data.get("password")
    if password is None or not isinstance(password, str):
        field_errors.setdefault("password", []).append("password is required and must be a string")
    elif len(password) < 8 or len(password) > 128:
        field_errors.setdefault("password", []).append("password must be between 8 and 128 characters")

    if field_errors:
        return _error("VALIDATION_ERROR", "validation failed", 400, fields=field_errors)

    email = email_raw.strip().lower()
    if User.query.filter_by(email=email).first() is not None:
        return _error("EMAIL_TAKEN", "email is already registered", 409)

    user = User(email=email, password_hash=generate_password_hash(password))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error("EMAIL_TAKEN", "email is already registered", 409)

    db.session.refresh(user)
    return jsonify(
        {
            "id": user.id,
            "email": user.email,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }
    ), 201

@bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("INVALID_CREDENTIALS", "invalid email or password", 401)
    email_raw = data.get("email")
    password = data.get("password")
    email = email_raw.strip().lower() if isinstance(email_raw, str) else ""
    user = User.query.filter_by(email=email).first() if email else None
    if user is None or not isinstance(password, str) or not user.verify_password(password):
        return _error("INVALID_CREDENTIALS", "invalid email or password", 401)

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=current_app.config.get("JWT_ACCESS_LIFETIME_MINUTES", 15)),
    }
    token = jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")
    return jsonify({"access_token": token}), 200

@bp.get("/me")
@jwt_required
def me():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return _error("UNAUTHORIZED", "user not found", 401)
    return jsonify({"id": user.id, "email": user.email, "role": g.current_role, "created_at": user.created_at.isoformat()}), 200

@bp.patch("/me")
@jwt_required
def update_me():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return _error("UNAUTHORIZED", "user not found", 401)

    data = request.get_json(silent=True)
    field_errors = {}
    if not isinstance(data, dict) or not data:
        field_errors.setdefault("body", []).append("must be a non-empty JSON object")
    else:
        extra = set(data.keys()) - {"email"}
        if extra:
            field_errors.setdefault("body", []).append(f"fields not allowed: {', '.join(sorted(extra))}")

    email_raw = data.get("email") if isinstance(data, dict) else None
    if not isinstance(email_raw, str):
        field_errors.setdefault("email", []).append("email is required and must be a string")
    else:
        email = email_raw.strip().lower()
        if not EMAIL_RE.match(email):
            field_errors.setdefault("email", []).append("email format is invalid")

    if field_errors:
        return _error("VALIDATION_ERROR", "validation failed", 400, fields=field_errors)

    if User.query.filter(User.email == email, User.id != user.id).first() is not None:
        return _error("EMAIL_TAKEN", "email is already registered", 409)

    user.email = email
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error("EMAIL_TAKEN", "email is already registered", 409)

    db.session.refresh(user)
    return jsonify({"id": user.id, "email": user.email, "role": g.current_role, "created_at": user.created_at.isoformat()}), 200

