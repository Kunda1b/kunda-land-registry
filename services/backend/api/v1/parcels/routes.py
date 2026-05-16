from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from services.backend import schemas
from services.backend.core.database import get_db
from services.backend.api.deps import RoleChecker
from services.backend.models.user_role import UserRole
from services.backend.services import parcel_service, cadastre_service

router = APIRouter()


@router.get("/", response_model=List[schemas.Parcel])
def read_parcels(
    skip: int = 0,
    limit: int = 100,
    lr_number: Optional[str] = None,
    jurisdiction: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return parcel_service.list_parcels(
        db, skip=skip, limit=limit, lr_number=lr_number, jurisdiction=jurisdiction
    )


@router.post(
    "/",
    response_model=schemas.Parcel,
    dependencies=[Depends(RoleChecker([UserRole.SURVEYOR, UserRole.ADMIN]))],
)
def create_parcel(parcel: schemas.ParcelCreate, db: Session = Depends(get_db)):
    return parcel_service.create_parcel(db, parcel)


@router.get("/within", response_model=List[schemas.Parcel])
def read_parcels_within(
    bbox: str = Query(..., description="minx,miny,maxx,maxy"),
    db: Session = Depends(get_db),
):
    try:
        return parcel_service.search_within_bbox(db, bbox)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/search", response_model=List[schemas.Parcel])
def search_parcels_by_location(
    lat: float = Query(..., description="Latitude of the center point"),
    lng: float = Query(..., description="Longitude of the center point"),
    radius_meters: float = Query(500, description="Search radius in meters"),
    db: Session = Depends(get_db),
):
    return parcel_service.search_by_proximity(db, lat, lng, radius_meters)


@router.post("/plans", response_model=schemas.SurveyPlan, dependencies=[Depends(RoleChecker([UserRole.SURVEYOR, UserRole.ADMIN]))])
def upload_survey_plan(plan: schemas.SurveyPlanCreate, db: Session = Depends(get_db)):
    return cadastre_service.upload_survey_plan(db, plan)


@router.post(
    "/boundary-drawings",
    response_model=schemas.ParcelBoundaryDrawing,
    dependencies=[Depends(RoleChecker([UserRole.SURVEYOR, UserRole.ADMIN]))],
)
def create_boundary_drawing(
    drawing: schemas.ParcelBoundaryDrawingCreate,
    db: Session = Depends(get_db),
):
    return cadastre_service.create_boundary_drawing(db, drawing)


@router.get("/boundary-drawings/{drawing_id}", response_model=schemas.ParcelBoundaryDrawing)
def get_boundary_drawing(drawing_id: UUID, db: Session = Depends(get_db)):
    return cadastre_service.get_boundary_drawing(db, drawing_id)


@router.get(
    "/{parcel_id}/boundary-drawings",
    response_model=List[schemas.ParcelBoundaryDrawing],
)
def list_parcel_boundary_drawings(parcel_id: UUID, db: Session = Depends(get_db)):
    return cadastre_service.list_parcel_boundary_drawings(db, parcel_id)


@router.get("/{id}", response_model=schemas.ParcelDetail)
def read_parcel(id: UUID, db: Session = Depends(get_db)):
    result = parcel_service.get_parcel_detail(db, id)
    if result is None:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return result
