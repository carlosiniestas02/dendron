from pyproj import Transformer
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform


def get_utm_etrs89_epsg_from_lon(lon: float) -> str:
    """Devuelve el CRS ETRS89 / UTM adecuado para una longitud en España."""
    # Husos UTM estándar: 28 (-18 a -12), 29 (-12 a -6), 30 (-6 a 0), 31 (0 a 6)
    if lon < -12.0:
        return "EPSG:25828"
    if lon < -6.0:
        return "EPSG:25829"
    if lon < 0.0:
        return "EPSG:25830"
    return "EPSG:25831"


def reproject_geometry(geom: BaseGeometry, src_crs: str, dst_crs: str) -> BaseGeometry:
    """Transforma una geometría Shapely entre dos códigos EPSG."""
    if src_crs.upper() == dst_crs.upper():
        return geom
    transformer = Transformer.from_crs(src_crs, dst_crs, always_xy=True)
    return transform(transformer.transform, geom)


def to_wgs84_lonlat(geom: BaseGeometry, src_crs: str) -> BaseGeometry:
    """Convierte cualquier geometría a grados (lon, lat) en EPSG:4326."""
    return reproject_geometry(geom, src_crs, "EPSG:4326")


def area_m2(geom: BaseGeometry, geom_crs: str) -> float:
    """Calcula el área real en m² proyectando al huso UTM ETRS89 correspondiente."""
    geom_4326 = to_wgs84_lonlat(geom, geom_crs)
    centroid = geom_4326.centroid
    utm_crs = get_utm_etrs89_epsg_from_lon(centroid.x)
    geom_utm = reproject_geometry(geom, geom_crs, utm_crs)
    return float(geom_utm.area)


def area_ha(geom: BaseGeometry, geom_crs: str) -> float:
    """Calcula el área real en hectáreas."""
    return area_m2(geom, geom_crs) / 10_000.0