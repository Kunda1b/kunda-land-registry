import re
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.openapi.utils import get_openapi
from services.backend.core.config import settings
from services.backend.core.versioning import API_ROADMAP, CURRENT_API_VERSION, ROADMAP_MARKDOWN

TAG_DESCRIPTIONS = [
    {"name": "versioning", "description": "Release metadata for the public API."},
    {"name": "parcels", "description": "Parcel search, mapping, and cadastral parcel records."},
    {"name": "transactions", "description": "Land transactions, approvals, and registration workflow steps."},
    {"name": "workflows", "description": "Operational queues, escalations, and role-based workflow actions."},
    {"name": "documents", "description": "Document upload, integrity checks, OCR, and document retrieval."},
    {"name": "titles", "description": "Title deeds, title certificates, and ownership history."},
    {"name": "cadastre", "description": "Survey plans and parcel boundary drawings."},
    {"name": "queue", "description": "Surveyor and registrar work queues."},
    {"name": "public", "description": "Public parcel and title verification endpoints."},
    {"name": "audit", "description": "Audit history for parcels and users."},
    {"name": "identity", "description": "Identity verification and trust signals."},
    {"name": "integrations", "description": "External integration and service connectivity endpoints."},
    {"name": "admin", "description": "Administrative registry operations."},
    {"name": "verification", "description": "Property verification requests, scoring, reviews, and fraud checks."},
    {"name": "registry", "description": "Registry lookups, ownership verification, charges, orders, and notifications."},
    {"name": "signatures", "description": "Digital signature verification and document signing."},
    {"name": "webhooks", "description": "Webhook subscriptions and delivery configuration."},
    {"name": "observability", "description": "Health, metrics, and runtime observability."},
]

COMMON_ERROR_RESPONSES = {
    "401": {
        "description": "Authentication credentials are missing or invalid.",
        "content": {
            "application/json": {
                "example": {
                    "error_code": "UNAUTHORIZED",
                    "message": "Authentication credentials were not provided or are invalid.",
                    "request_id": "c6f6bce5-2f23-44f8-a8de-5f7b9a9f51f7",
                }
            }
        },
    },
    "403": {
        "description": "The authenticated user does not have permission for this action.",
        "content": {
            "application/json": {
                "example": {
                    "error_code": "FORBIDDEN",
                    "message": "You do not have permission to perform this action.",
                    "request_id": "c6f6bce5-2f23-44f8-a8de-5f7b9a9f51f7",
                }
            }
        },
    },
    "429": {
        "description": "Rate limit exceeded.",
        "content": {
            "application/json": {
                "example": {
                    "error": "Rate limit exceeded: 60 per 1 minute",
                }
            }
        },
    },
    "500": {
        "description": "Unexpected server error.",
        "content": {
            "application/json": {
                "example": {
                    "error_code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred",
                    "request_id": "c6f6bce5-2f23-44f8-a8de-5f7b9a9f51f7",
                }
            }
        },
    },
}

SUMMARY_REPLACEMENTS = {
    "V2 1": "",
    "Api": "API",
    "Id": "ID",
    "Ocr": "OCR",
    "Gis": "GIS",
}


def clean_operation_summary(summary: str | None, operation_id: str | None) -> str:
    value = summary or operation_id or "API endpoint"
    value = value.replace("_", " ")
    value = re.sub(r"\s+", " ", value).strip()
    for old, new in SUMMARY_REPLACEMENTS.items():
        value = value.replace(old, new)
    return value.strip()


def enrich_openapi_schema(openapi_schema: dict) -> dict:
    openapi_schema["tags"] = TAG_DESCRIPTIONS
    openapi_schema.setdefault("servers", [{"url": settings.API_VERSION_STR, "description": "v1.0.0 local API"}])
    for path_item in openapi_schema.get("paths", {}).values():
        for method in ("get", "post", "put", "patch", "delete", "options", "head", "trace"):
            operation = path_item.get(method)
            if not operation:
                continue
            operation["summary"] = clean_operation_summary(
                operation.get("summary"),
                operation.get("operationId"),
            )
            responses = operation.setdefault("responses", {})
            if operation.get("security"):
                responses.setdefault("401", COMMON_ERROR_RESPONSES["401"])
                responses.setdefault("403", COMMON_ERROR_RESPONSES["403"])
            responses.setdefault("429", COMMON_ERROR_RESPONSES["429"])
            responses.setdefault("500", COMMON_ERROR_RESPONSES["500"])
    return openapi_schema


def generate_operation_id(route: APIRoute) -> str:
    method = sorted(route.methods or ["GET"])[0].lower()
    path = route.path_format
    if path.startswith(settings.API_VERSION_STR):
        path = path.removeprefix(settings.API_VERSION_STR)
    path_slug = (
        path.strip("/")
        .replace("/", "_")
        .replace("{", "")
        .replace("}", "")
        .replace("-", "_")
        .replace(".", "_")
    )
    tag = route.tags[0] if route.tags else "root"
    parts = [tag, route.name, method]
    if path_slug:
        parts.append(path_slug)
    return "_".join(parts)


def setup_openapi(app: FastAPI) -> None:
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        openapi_schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        openapi_schema["info"]["x-current-release"] = CURRENT_API_VERSION
        openapi_schema["info"]["x-release-roadmap"] = API_ROADMAP
        app.openapi_schema = enrich_openapi_schema(openapi_schema)
        return app.openapi_schema

    app.openapi = custom_openapi
