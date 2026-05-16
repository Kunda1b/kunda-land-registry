from geoalchemy2.elements import WKTElement

from services.backend.schemas.parcel import GeoJSONPolygon


def geojson_polygon_to_wkt(polygon: GeoJSONPolygon) -> str:
    """Converts a GeoJSONPolygon schema to a WKT POLYGON string for PostGIS storage.
    
    Automatically closes open rings (repeats the first point at the end).
    """
    rings = []
    for ring in polygon.coordinates:
        if len(ring) < 4:
            raise ValueError("Polygon rings must contain at least four points")

        closed_ring = list(ring)
        if closed_ring[0] != closed_ring[-1]:
            closed_ring.append(closed_ring[0])

        points = ", ".join([f"{point[0]} {point[1]}" for point in closed_ring])
        rings.append(f"({points})")

    return f"POLYGON({', '.join(rings)})"


def geojson_polygon_to_wkt_element(polygon: GeoJSONPolygon, srid: int = 4326) -> WKTElement:
    return WKTElement(geojson_polygon_to_wkt(polygon), srid=srid)


def bbox_string_to_wkt_element(bbox: str, srid: int = 4326) -> WKTElement:
    try:
        minx, miny, maxx, maxy = map(float, bbox.split(","))
    except ValueError as exc:
        raise ValueError("Invalid bbox format. Use minx,miny,maxx,maxy") from exc

    if minx >= maxx or miny >= maxy:
        raise ValueError("Invalid bbox bounds. Minimum coordinates must be less than maximum coordinates")

    bbox_wkt = (
        f"POLYGON(({minx} {miny}, {maxx} {miny}, {maxx} {maxy}, "
        f"{minx} {maxy}, {minx} {miny}))"
    )
    return WKTElement(bbox_wkt, srid=srid)
