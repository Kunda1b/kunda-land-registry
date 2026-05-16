from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from services.backend.core.database import get_db
from services.backend.services import parcel_service, cadastre_service
from services.backend import schemas

router = APIRouter()

@router.get("/", response_model=List[schemas.Parcel])
def list_parcels(
    skip: int = 0,
    limit: int = 100,
    lr_number: Optional[str] = None,
    jurisdiction: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return parcel_service.list_parcels(db, skip=skip, limit=limit, lr_number=lr_number, jurisdiction=jurisdiction)

@router.post("/", response_model=schemas.Parcel)
def create_parcel(parcel: schemas.ParcelCreate, db: Session = Depends(get_db)):
    try:
        return parcel_service.create_parcel(db, parcel)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/within", response_model=List[schemas.Parcel])
def parcels_within(bbox: str = Query(...), db: Session = Depends(get_db)):
    return parcel_service.search_within_bbox(db, bbox)

@router.get("/search", response_model=List[schemas.Parcel])
def search_parcels(
    lat: float = Query(...), 
    lng: float = Query(...), 
    radius_meters: float = 500,
    db: Session = Depends(get_db)
):
    return parcel_service.search_by_proximity(db, lat, lng, radius_meters)

@router.get("/{id}", response_model=schemas.ParcelDetail)
def get_parcel(id: UUID, db: Session = Depends(get_db)):
    result = parcel_service.get_parcel_detail(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return result

@router.get("/{id}/maps/tile")
def map_tile(id: UUID, z: int, x: int, y: int):
    return {"status": "stub", "tile": f"{z}/{x}/{y}"}

@router.post("/plans", response_model=schemas.SurveyPlan)
def upload_survey_plan(plan: schemas.SurveyPlanCreate, db: Session = Depends(get_db)):
    return cadastre_service.upload_survey_plan(db, plan)

@router.post("/boundary-drawings", response_model=schemas.ParcelBoundaryDrawing)
def create_boundary_drawing(drawing: schemas.ParcelBoundaryDrawingCreate, db: Session = Depends(get_db)):
    return cadastre_service.create_boundary_drawing(db, drawing)

@router.get("/boundary-drawings/{drawing_id}", response_model=schemas.ParcelBoundaryDrawing)
def get_boundary_drawing(drawing_id: UUID, db: Session = Depends(get_db)):
    result = cadastre_service.get_boundary_drawing(db, drawing_id)
    if not result:
        raise HTTPException(status_code=404, detail="Boundary drawing not found")
    return result

@router.get("/{parcel_id}/boundary-drawings", response_model=List[schemas.ParcelBoundaryDrawing])
def list_boundary_drawings(parcel_id: UUID, db: Session = Depends(get_db)):
    return cadastre_service.list_parcel_boundary_drawings(db, parcel_id)
