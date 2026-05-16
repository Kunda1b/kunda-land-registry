from fastapi import Request, status, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger

# Global metrics for basic observability
app_metrics = {"4xx": 0, "5xx": 0}

async def http_exception_handler(request: Request, exc: HTTPException):
    if 400 <= exc.status_code < 500:
        app_metrics["4xx"] += 1
    elif exc.status_code >= 500:
        app_metrics["5xx"] += 1

    error_code = {
        status.HTTP_401_UNAUTHORIZED: "UNAUTHORIZED",
        status.HTTP_403_FORBIDDEN: "FORBIDDEN",
        status.HTTP_404_NOT_FOUND: "NOT_FOUND",
        status.HTTP_409_CONFLICT: "CONFLICT",
        status.HTTP_422_UNPROCESSABLE_ENTITY: "VALIDATION_ERROR",
        status.HTTP_429_TOO_MANY_REQUESTS: "RATE_LIMITED",
    }.get(exc.status_code, "HTTP_ERROR")

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": error_code,
            "message": str(exc.detail),
            "request_id": getattr(request.state, "request_id", None),
        },
        headers=exc.headers,
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    app_metrics["4xx"] += 1
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join([str(loc) for loc in error["loc"] if loc != "body"]),
            "msg": error["msg"],
            "code": error["type"]
        })
    return JSONResponse(
        status_code=422,
        content={
            "error_code": "VALIDATION_ERROR",
            "message": "The request contains invalid data",
            "details": errors,
            "request_id": getattr(request.state, "request_id", None),
        },
    )

async def global_exception_handler(request: Request, exc: Exception):
    app_metrics["5xx"] += 1
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred",
            "request_id": getattr(request.state, "request_id", None)
        },
    )
