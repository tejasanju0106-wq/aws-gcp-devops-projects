import functions_framework
from flask import jsonify
import re
import json

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def log_event(severity, message, **extra):
    entry = {"severity": severity, "message": message, "functionName": "validate-input"}
    entry.update(extra)
    print(json.dumps(entry))


@functions_framework.http
def validate_input(request):
    request_json = request.get_json(silent=True)

    if not request_json:
        log_event("WARNING", "No input data received on validate-input")
        return jsonify({"status": "error", "message": "No input data received"}), 400

    email = request_json.get("email", "")
    name = request_json.get("name", "")

    if not email or not re.match(EMAIL_PATTERN, email):
        log_event("INFO", "Rejected invalid email format", email=email)
        return jsonify({"status": "error", "message": "Invalid or missing email"}), 400

    if not name:
        log_event("INFO", "Rejected missing name")
        return jsonify({"status": "error", "message": "Missing name"}), 400

    log_event("INFO", "Input validated successfully", email=email)

    return jsonify({
        "status": "success",
        "message": "Input validated successfully",
        "data": {"email": email, "name": name}
    }), 200