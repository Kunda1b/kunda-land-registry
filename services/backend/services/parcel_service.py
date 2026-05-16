from typing import List, Optional
from uuid import UUID

from geoalchemy2 import functions as spatial_func
from geoalchemy2 import Geography, Geometry
from geoalchemy2.elements import WKTElement
from sqlalchemy.orm import Session

from services.backend import models, schemas
from services.backend.services.gis import geojson_polygon_to_wkt_element, bbox_string_to_wkt_element


def list_parcels(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    lr_number: Optional[str] = None,
    jurisdiction: Optional[str] = None,
) -> List[models.LandParcel]:
    query = db.query(models.LandParcel)
    if lr_number:
        query = query.filter(models.LandParcel.lr_number.ilike(f"%{lr_number}%"))
    if jurisdiction:
        query = query.filter(models.LandParcel.jurisdiction_code == jurisdiction)
    return query.offset(skip).limit(limit).all()


def create_parcel(db: Session, parcel_in: schemas.ParcelCreate) -> models.LandParcel:
    geom = geojson_polygon_to_wkt_element(parcel_in.coordinates)

    overlapping = find_overlapping_parcels(db, geom)
    if overlapping:
        raise ValueError(
            f"Spatial conflict: Parcel overlaps with existing parcel LR#: {overlapping.lr_number}"
        )

    calculated_area = db.scalar(spatial_func.ST_Area(geom.cast(Geometry)))

    parcel_data = parcel_in.model_dump(exclude={"coordinates", "area_sqm"})
    db_parcel = models.LandParcel(
        **parcel_data,
        coordinates=geom,
        area_sqm=calculated_area if calculated_area and calculated_area > 0 else parcel_in.area_sqm,
    )

    db.add(db_parcel)
    db.commit()
    db.refresh(db_parcel)
    return db_parcel


def get_parcel_detail(db: Session, parcel_id: UUID) -> Optional[dict]:
    db_parcel = db.query(models.LandParcel).filter(models.LandParcel.id == parcel_id).first()
    if db_parcel is None:
        return None

    owners = db.query(models.Owner).join(models.OwnershipHistory).filter(
        models.OwnershipHistory.parcel_id == parcel_id,
        models.OwnershipHistory.valid_to.is_(None),
    ).all()

    titles = db.query(models.TitleDeed).filter(
        models.TitleDeed.parcel_id == parcel_id,
    ).all()

    latest_verification = db.query(models.VerificationScore).join(
        models.PropertyVerificationRequest,
    ).filter(
        models.PropertyVerificationRequest.parcel_id == parcel_id,
    ).order_by(models.VerificationScore.created_at.desc()).first()

    return schemas.ParcelDetail(
        **schemas.Parcel.from_orm(db_parcel).model_dump(),
        current_owners=owners,
        active_titles=titles,
        fraud_risk_level=latest_verification.risk_level if latest_verification else "Unknown",
        encumbrances=[],
    )


def find_overlapping_parcels(
    db: Session, geometry: WKTElement, exclude_id: Optional[UUID] = None
) -> Optional[models.LandParcel]:
    query = db.query(models.LandParcel).filter(
        spatial_func.ST_Intersects(models.LandParcel.coordinates, geometry),
    )
    if exclude_id:
        query = query.filter(models.LandParcel.id != exclude_id)
    return query.first()


def search_by_proximity(
    db: Session, lat: float, lng: float, radius_meters: float
) -> List[models.LandParcel]:
    point_wkt = f"POINT({lng} {lat})"
    point_geom = WKTElement(point_wkt, srid=4326)

    return db.query(models.LandParcel).filter(
        spatial_func.ST_DWithin(
            models.LandParcel.coordinates.cast(Geography),
            point_geom.cast(Geography),
            radius_meters,
        ),
    ).all()


def search_within_bbox(db: Session, bbox_str: str) -> List[models.LandParcel]:
    bbox_geom = bbox_string_to_wkt_element(bbox_str)
    return db.query(models.LandParcel).filter(
        spatial_func.ST_Within(models.LandParcel.coordinates, bbox_geom),
    ).all()
