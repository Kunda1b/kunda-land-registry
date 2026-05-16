from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from services.backend.core.config import settings
from services.backend.core.observability import setup_observability
from services.backend.api.v1.routes import api_router
from services.backend.api.v1.middleware import AuditMiddleware, IdempotencyMiddleware, CorrelationMiddleware
import uuid

def create_app() -> FastAPI:
    app = FastAPI(
        title="Kunda API Gateway",
        description="The Digital Land Infrastructure for The Gambia",
        version="1.0.0",
        docs_url="/docs",
    )
    
    # Core setup
    setup_observability(app)
    
    # Middleware
    app.add_middleware(CorrelationMiddleware)
    app.add_middleware(AuditMiddleware)
    app.add_middleware(IdempotencyMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Routes
    app.include_router(api_router, prefix=settings.API_VERSION_STR)
    
    # Health
    @app.get("/healthz")
    def healthz():
        return {"status": "ok", "service": "kunda-api-gateway"}
    
    return services.backend

services.backend = create_app()
