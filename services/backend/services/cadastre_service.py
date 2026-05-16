from typing import List, Optional
from uuid import UUID

from geoalchemy2 import functions as spatial_func
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.repositories import get_or_404
from services.backend.services.gis import geojson_polygon_to_wkt_element


def upload_survey_plan(db: Session, plan_in: schemas.SurveyPlanCreate) -> models.SurveyPlan:
    geom = geojson_polygon_to_wkt_element(plan_in.boundary)

    db_plan = models.SurveyPlan(
        plan_number=plan_in.plan_number,
        survey_date=plan_in.survey_date,
        surveyor_name=plan_in.surveyor_name,
        boundary=geom,
        parcel_id=plan_in.parcel_id,
    )

    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    return db_plan


def create_boundary_drawing(
    db: Session, drawing_in: schemas.ParcelBoundaryDrawingCreate
) -> models.ParcelBoundaryDrawing:
    verification_request = None
    parcel_id = drawing_in.parcel_id

    if drawing_in.verification_request_id:
        verification_request = get_or_404(
            db, models.PropertyVerificationRequest, drawing_in.verification_request_id,
            detail="Verification request not found",
        )
        parcel_id = parcel_id or verification_request.parcel_id

    if parcel_id:
        get_or_404(db, models.LandParcel, parcel_id, detail="Parcel not found")

    boundary = geojson_polygon_to_wkt_element(drawing_in.coordinates)

    conflict_query = db.query(models.LandParcel).filter(
        spatial_func.ST_Intersects(models.LandParcel.coordinates, boundary),
    )
    if parcel_id:
        conflict_query = conflict_query.filter(models.LandParcel.id != parcel_id)
    conflicts = conflict_query.limit(10).all()

    validation_summary = {
        "coordinate_system": drawing_in.coordinate_system,
        "conflict_count": len(conflicts),
        "conflicting_lr_numbers": [p.lr_number for p in conflicts],
    }

    db_drawing = models.ParcelBoundaryDrawing(
        parcel_id=parcel_id,
        verification_request_id=drawing_in.verification_request_id,
        boundary=boundary,
        coordinate_system=drawing_in.coordinate_system,
        drawn_by=drawing_in.drawn_by,
        source=drawing_in.source,
        status=drawing_in.status,
        validation_summary=validation_summary,
    )

    db.add(db_drawing)
    db.commit()
    db.refresh(db_drawing)
    return db_drawing


def get_boundary_drawing(db: Session, drawing_id: UUID) -> models.ParcelBoundaryDrawing:
    return get_or_404(
        db, models.ParcelBoundaryDrawing, drawing_id,
        detail="Boundary drawing not found",
    )


def list_parcel_boundary_drawings(
    db: Session, parcel_id: UUID
) -> List[models.ParcelBoundaryDrawing]:
    return db.query(models.ParcelBoundaryDrawing).filter(
        models.ParcelBoundaryDrawing.parcel_id == parcel_id,
    ).order_by(models.ParcelBoundaryDrawing.created_at.desc()).all()
