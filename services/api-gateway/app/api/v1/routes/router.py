from fastapi import APIRouter
from services.backend.core.config import settings
from services.backend.core.versioning import API_ROADMAP, CURRENT_API_VERSION

api_router = APIRouter()

@api_router.get("/versions", tags=["versioning"])
def list_api_versions():
    return {
        "current": CURRENT_API_VERSION,
        "api_prefix": settings.API_VERSION_STR,
        "roadmap": API_ROADMAP,
    }
