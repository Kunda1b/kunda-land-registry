from fastapi import FastAPI, Request, status, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uuid
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text

from services.backend.api.release import api_router
from services.backend.core.config import settings
from services.backend.core.versioning import CURRENT_API_VERSION, ROADMAP_MARKDOWN
from services.backend.core.openapi import setup_openapi, generate_operation_id
from services.backend.core.exceptions import (
    http_exception_handler,
    validation_exception_handler,
    global_exception_handler,
)
from services.backend.core.logging import setup_logging
from services.backend.core.audit import AuditMiddleware
from services.backend.core.idempotency import IdempotencyMiddleware
from services.backend.core.database import SessionLocal
from services.backend.docs_ui import get_docs_html

# Initialize logging
setup_logging()

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "A secure and scalable API for managing land parcels, ownership, and "
        "transactions in The Gambia.\n\n"
        "## Release roadmap\n\n"
        f"{ROADMAP_MARKDOWN}"
    ),
    version=settings.API_VERSION_LABEL,
    docs_url=None,
    generate_unique_id_function=generate_operation_id,
)

# Setup OpenAPI
setup_openapi(app)

# Exception handlers
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/docs", include_in_schema=False)
async def custom_docs():
    return get_docs_html()

@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response

app.state.limiter = limiter

# Middleware (Order matters: Idempotency -> Audit -> CORS)
app.add_middleware(AuditMiddleware)
app.add_middleware(IdempotencyMiddleware)

# CORS configuration
allow_origins = ["*"] if settings.CORS_ALLOW_ALL_ORIGINS else settings.CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials="*" not in allow_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_VERSION_STR)

@app.get("/")
async def root():
    return {
        "message": "Welcome to the Gambian Land Registry API",
        "current_release": CURRENT_API_VERSION,
        "api_prefix": settings.API_VERSION_STR,
        "versions_url": f"{settings.API_VERSION_STR}/versions",
    }

@app.get("/healthz", include_in_schema=False)
async def healthz():
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "release": CURRENT_API_VERSION,
    }

@app.get("/readyz", include_in_schema=False)
async def readyz():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error_code": "SERVICE_UNAVAILABLE",
                "message": "Database is not ready",
            },
        )
    finally:
        db.close()

    return {"status": "ready", "database": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
