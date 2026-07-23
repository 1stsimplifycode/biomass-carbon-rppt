"""
Crown polygon access via QGIS's own geometry/CRS API (not shapely/geopandas,
consistent with the manuscript pipeline itself, which handles crown geometry
as plain dicts, not GeoDataFrames -- see core/VENDORED_FROM.md).

QGIS-dependent (imports qgis.core) -- only testable via qgis_process (Tier 2),
not plain pytest. Keep all QGIS-independent logic in core/ instead.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsFeature,
    QgsGeometry,
    QgsProject,
    QgsVectorLayer,
    QgsWkbTypes,
)


class ProjectedCRSRequiredError(ValueError):
    """Raised when the working CRS is geographic (degrees), not projected (metres).

    Crown area/perimeter/circularity feed directly into the allometric
    baseline -- computing them in degrees would silently produce nonsense
    values rather than a crash, which is worse than failing loudly here.
    """


def resolve_working_crs(vector_layer: QgsVectorLayer, raster_crs: QgsCoordinateReferenceSystem) -> QgsCoordinateReferenceSystem:
    """
    The raster's own CRS is the working CRS (geometry features must be in the
    same metric units the raster patch-derived features implicitly assume).
    Hard-fails if it is geographic rather than projected.
    """
    if raster_crs.isGeographic():
        raise ProjectedCRSRequiredError(
            f"Raster CRS '{raster_crs.authid()}' is geographic (degrees), not projected "
            f"(metres). Crown area/perimeter/circularity would be computed in degree^2/degrees "
            f"and silently feed a wrong allometric baseline. Reproject the raster (and crown "
            f"layer) to an appropriate projected/metric CRS (e.g. the local UTM zone) before "
            f"running this algorithm."
        )
    return raster_crs


def iter_crown_polygons(
    vector_layer: QgsVectorLayer,
    working_crs: QgsCoordinateReferenceSystem,
    agb_field: Optional[str] = None,
) -> List[Dict]:
    """
    Yield one dict per polygon feature: {"vertices_xy": [(x,y), ...], "agb_kg": float|None, "fid": int}.

    vertices_xy are the exterior-ring vertices of the feature's geometry,
    reprojected into working_crs (metres). Multi-part polygons use only the
    largest part by vertex count (a documented, deliberate simplification --
    RPPT's geometry features are per-crown scalars, and a rare multi-part
    crown polygon is treated as its dominant part rather than silently summed
    or split, either of which would double-count or mis-attribute AGB).
    """
    layer_crs = vector_layer.crs()
    needs_transform = layer_crs != working_crs
    transform = None
    if needs_transform:
        transform = QgsCoordinateTransform(layer_crs, working_crs, QgsProject.instance())

    if vector_layer.geometryType() != QgsWkbTypes.PolygonGeometry:
        raise ValueError(
            f"Crown layer must be a polygon layer, got geometry type "
            f"{QgsWkbTypes.geometryDisplayString(vector_layer.geometryType())}"
        )

    field_idx = -1
    if agb_field:
        field_idx = vector_layer.fields().indexOf(agb_field)
        if field_idx < 0:
            raise ValueError(f"AGB field '{agb_field}' not found in crown layer attributes")

    feature: QgsFeature
    for feature in vector_layer.getFeatures():
        geom = feature.geometry()
        if geom is None or geom.isEmpty():
            continue
        if needs_transform:
            geom = QgsGeometry(geom)
            geom.transform(transform)

        if geom.isMultipart():
            parts = geom.asMultiPolygon()
            if not parts:
                continue
            ring = max(parts, key=lambda part: len(part[0]))[0]
        else:
            poly = geom.asPolygon()
            if not poly:
                continue
            ring = poly[0]

        vertices_xy = [(pt.x(), pt.y()) for pt in ring]
        if len(vertices_xy) < 3:
            continue

        agb_kg = None
        if field_idx >= 0:
            val = feature.attribute(field_idx)
            if val is not None:
                try:
                    agb_kg = float(val)
                except (TypeError, ValueError):
                    agb_kg = None

        yield {"vertices_xy": vertices_xy, "agb_kg": agb_kg, "fid": feature.id()}


def bbox_pixel_from_vertices(vertices_xy: List[Tuple[float, float]], raster_source) -> Tuple[int, int, int, int]:
    """World-coordinate polygon vertices -> pixel-space (row0, col0, row1, col1) bbox."""
    cols, rows = [], []
    for x, y in vertices_xy:
        c, r = raster_source.world_to_pixel(x, y)
        cols.append(c)
        rows.append(r)
    return int(min(rows)), int(min(cols)), int(max(rows)) + 1, int(max(cols)) + 1
