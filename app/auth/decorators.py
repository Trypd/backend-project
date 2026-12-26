from functools import wraps

import jwt
from flask import current_app, g, jsonify, request


def jwt_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "missing or malformed Bearer token"}}), 401
        token = header.split(" ", 1)[1].strip()
        if not token:
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "missing or malformed Bearer token"}}), 401
        try:
            payload = jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"])
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": {"code": "TOKEN_EXPIRED", "message": "token has expired"}}), 401
        except (jwt.PyJWTError, KeyError, ValueError, TypeError):
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "invalid token"}}), 401
        g.current_user_id = user_id
        g.current_role = payload.get("role")
        return view(*args, **kwargs)
    return wrapped
