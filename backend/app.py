"""FastAPI REST controllers; launch with python -m uvicorn app:app."""
import json
import logging
from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

import service

app = FastAPI(title="Maker-Checker POC", version="2.0.0")
logger = logging.getLogger(__name__)
Role = Annotated[str, Header(alias="X-User-Role")]


def response(data, status=200):
    return JSONResponse(
        jsonable_encoder(data, custom_encoder={
            datetime: lambda value: (
                value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
            ).isoformat()
        }),
        status_code=status,
    )


async def parse_body(request: Request, optional: bool = False):
    raw = await request.body()
    if optional and not raw:
        return None
    if len(raw) > 64 * 1024:
        raise service.ApiError("Request too large.", 413)
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        raise service.ApiError("Content-Type must be application/json.", 415)
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeError):
        raise service.ApiError("Invalid JSON.") from None
    if not isinstance(data, dict):
        raise service.ApiError("Expected a JSON object.")
    return data


async def required_body(request: Request):
    return await parse_body(request)


async def optional_body(request: Request):
    return await parse_body(request, optional=True)


@app.exception_handler(service.ApiError)
async def business_error(request, error):
    return response({"error": str(error)}, error.status)


@app.exception_handler(RequestValidationError)
async def validation_error(request, error):
    return response({"error": "Invalid request parameters."}, 400)


@app.exception_handler(HTTPException)
async def http_error(request, error):
    return response({"error": error.detail}, error.status_code)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, error):
    logger.error("Database operation failed (%s)", type(error).__name__)
    return response({"error": "Database operation failed. Check the backend configuration."}, 503)


BASE = "/api/v1/applications"


def body_docs(required=True, creation=False):
    properties = {
        name: {"type": "string", "maxLength": limit}
        for name, limit in service.FIELDS.items()
    }
    if creation:
        properties["status"] = {"type": "string", "enum": [service.DRAFT, service.PENDING], "default": service.DRAFT}
    return {"requestBody": {
        "required": required,
        "content": {"application/json": {"schema": {"type": "object", "properties": properties}}},
    }}


@app.get(BASE)
def list_applications(role: Role = ""):
    return response(service.list_all(role))


@app.get(BASE + "/{application_id}")
def get_application(application_id: int, role: Role = ""):
    return response(service.get_one(role, application_id))


@app.post(BASE, status_code=201, openapi_extra=body_docs(creation=True))
def create_application(data: Annotated[dict, Depends(required_body)], role: Role = ""):
    return response(service.create(role, data), 201)


@app.put(BASE + "/{application_id}", openapi_extra=body_docs())
def edit_application(application_id: int, data: Annotated[dict, Depends(required_body)], role: Role = ""):
    return response(service.edit(role, application_id, data))


@app.post(BASE + "/{application_id}/submit", openapi_extra=body_docs(required=False))
def submit_application(application_id: int, data: Annotated[Any, Depends(optional_body)], role: Role = ""):
    return response(service.submit(role, application_id, data))


@app.post(BASE + "/{application_id}/approve")
def approve_application(application_id: int, role: Role = ""):
    return response(service.approve(role, application_id))


@app.post(BASE + "/{application_id}/reject")
def reject_application(application_id: int, role: Role = ""):
    return response(service.reject(role, application_id))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=5000)
