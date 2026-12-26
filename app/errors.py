from flask import jsonify


def _error(code, message, status, fields=None):
    payload = {"code": code, "message": message}
    if fields is not None:
        payload["fields"] = fields
    return jsonify({"error": payload}), status
