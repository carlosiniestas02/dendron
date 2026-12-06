import math

from pyproj import CRS
from shapely import wkt
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry


class ValidationError(ValueError):
    """Error de validación de datos de entrada de la finca."""


def _coordinates_are_finite(geom: BaseGeometry) -> bool:
    """Comprueba que todas las coordenadas X/Y de los anillos son finitas."""
    polygons = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    for polygon in polygons:
        rings = [polygon.exterior, *polygon.interiors]
        for ring in rings:
            for coordinate in ring.coords:
                if not math.isfinite(float(coordinate[0])) or not math.isfinite(
                    float(coordinate[1])
                ):
                    return False
    return True


def validate_finca_input(wkt_text: str, crs: str | None) -> tuple[BaseGeometry, str]:
    """Valida una finca sin inferir su CRS ni reparar automáticamente su geometría."""
    if not crs or not str(crs).strip():
        raise ValidationError(
            "Falta indicar el sistema de coordenadas (CRS). No se asume ninguno por defecto."
        )

    crs_clean = str(crs).strip().upper()
    try:
        CRS.from_user_input(crs_clean)
    except Exception as exc:
        raise ValidationError(
            f"El sistema de coordenadas '{crs_clean}' no es reconocido. "
            "Indica un CRS válido, por ejemplo EPSG:23030."
        ) from exc

    if not wkt_text or not str(wkt_text).strip():
        raise ValidationError("La geometría WKT está vacía.")

    try:
        geom = wkt.loads(wkt_text.strip())
    except Exception as exc:
        raise ValidationError(f"La geometría WKT no tiene un formato válido: {exc}") from exc

    if geom.is_empty:
        raise ValidationError("La geometría está vacía.")

    if not isinstance(geom, (Polygon, MultiPolygon)):
        raise ValidationError(
            "La geometría de una finca debe ser un polígono (Polygon o MultiPolygon)."
        )

    if not _coordinates_are_finite(geom):
        raise ValidationError("La geometría contiene coordenadas no numéricas o no finitas.")

    if not geom.is_valid:
        raise ValidationError(
            "La geometría no es válida (por ejemplo, su límite se cruza consigo mismo). "
            "No se repara automáticamente para no alterar la superficie."
        )

    area_en_unidades_crs = float(geom.area)
    if not math.isfinite(area_en_unidades_crs) or area_en_unidades_crs <= 0:
        raise ValidationError("La geometría no tiene una superficie positiva y finita.")

    return geom, crs_clean
