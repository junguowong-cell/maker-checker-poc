"""Flask REST controllers. Run with python app.py."""
from datetime import datetime, timezone
from flask import Flask, jsonify, request
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException
from mysql.connector import Error as MySQLError
import service


class UTCJSONProvider(DefaultJSONProvider):
    @staticmethod
    def default(value):
        if isinstance(value, datetime):
            return value.replace(tzinfo=timezone.utc).isoformat()
        return DefaultJSONProvider.default(value)


app = Flask(__name__)
app.json = UTCJSONProvider(app)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


def role():
    return request.headers.get("X-User-Role", "")


def body(optional=False):
    if optional and not request.get_data():
        return None
    if not request.is_json:
        raise service.ApiError("Content-Type must be application/json.", 415)
    data = request.get_json()
    if not isinstance(data, dict):
        raise service.ApiError("Expected a JSON object.")
    return data


@app.errorhandler(service.ApiError)
def business_error(error):
    return jsonify(error=str(error)), error.status


@app.errorhandler(HTTPException)
def http_error(error):
    return jsonify(error=error.description), error.code


@app.errorhandler(MySQLError)
def database_error(error):
    app.logger.error("MySQL operation failed: %s", error.errno)
    return jsonify(error="Database operation failed. Check the backend configuration."), 503


@app.get("/api/v1/applications")
def list_applications():
    return jsonify(service.list_all(role()))


@app.get("/api/v1/applications/<int:application_id>")
def get_application(application_id):
    return jsonify(service.get_one(role(), application_id))


@app.post("/api/v1/applications")
def create_application():
    return jsonify(service.create(role(), body())), 201


@app.put("/api/v1/applications/<int:application_id>")
def edit_application(application_id):
    return jsonify(service.edit(role(), application_id, body()))


@app.post("/api/v1/applications/<int:application_id>/submit")
def submit_application(application_id):
    return jsonify(service.submit(role(), application_id, body(optional=True)))


@app.post("/api/v1/applications/<int:application_id>/approve")
def approve_application(application_id):
    return jsonify(service.approve(role(), application_id))


@app.post("/api/v1/applications/<int:application_id>/reject")
def reject_application(application_id):
    return jsonify(service.reject(role(), application_id))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
