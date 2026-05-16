from fastapi import APIRouter

from services.backend.application.services import analytics_service

router = APIRouter()


@router.get("/stats")
def get_stats():
    return analytics_service.get_system_stats()


@router.get("/health")
def health():
    return {"status": "ok", "service": "analytics-service"}


@router.get("/readiness")
def readiness():
    return {"status": "ready"}


@router.get("/metrics")
def get_metrics():
    return analytics_service.get_system_metrics()


@router.get("/data-quality")
def get_data_quality():
    return analytics_service.get_data_quality_report()
