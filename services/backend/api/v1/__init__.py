from fastapi import APIRouter

from services.backend.api.v1 import (
    admin,
    auth,
    charges,
    documents,
    fraud,
    parcels,
    public,
    registry,
    titles,
    transfers,
    trust,
    users,
)

v1_router = APIRouter()

# Domain routers mounted under their prefixes
v1_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
v1_router.include_router(users.router, prefix="/users", tags=["users"])
v1_router.include_router(parcels.router, prefix="/parcels", tags=["parcels"])
v1_router.include_router(public.router, prefix="/public", tags=["public"])
v1_router.include_router(registry.router, prefix="/registry", tags=["registry"])
v1_router.include_router(titles.router, prefix="/titles", tags=["titles"])
v1_router.include_router(charges.router, prefix="/charges", tags=["charges"])
v1_router.include_router(transfers.router, prefix="/transfers", tags=["transfers"])
v1_router.include_router(documents.router, prefix="/documents", tags=["documents"])
v1_router.include_router(trust.router, prefix="/trust", tags=["trust"])
v1_router.include_router(fraud.router, prefix="/fraud", tags=["fraud"])
v1_router.include_router(admin.router, prefix="/admin", tags=["admin"])

__all__ = ["v1_router"]
