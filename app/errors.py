from flask import jsonify


def _error(code, message, status, fields=None):
    payload = {"code": code, "message": message}
    if fields is not None:
        payload["fields"] = fields
    return jsonify({"error": payload}), status


def register_error_handlers(app):
    def handle_400(e):
        return _error("BAD_REQUEST", "bad request", 400)

    def handle_404(e):
        return _error("NOT_FOUND", "endpoint not found", 404)

    def handle_405(e):
        return _error("METHOD_NOT_ALLOWED", "method not allowed", 405)

    def handle_500(e):
        return _error("INTERNAL_ERROR", "internal server error", 500)

    app.register_error_handler(400, handle_400)
    app.register_error_handler(404, handle_404)
    app.register_error_handler(405, handle_405)
    app.register_error_handler(500, handle_500)
