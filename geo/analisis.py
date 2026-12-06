from dataclasses import dataclass
from typing import Any

from shapely.geometry.base import BaseGeometry

from geo.catastro import (
    CapaEstado,
    ParcelaCatastro,
    consultar_parcela_por_refcat,
    consultar_parcelas_bbox,
)
from geo.crs import area_ha, area_m2, reproject_geometry, to_wgs84_lonlat
from geo.validacion import ValidationError, validate_finca_input


@dataclass
class ParcelaEnFinca:
    refcat: str
    ha_dentro: float
    pct_finca: float
    pct_parcela: float
    intersection_4326: BaseGeometry


@dataclass
class AnalisisFincaResultado:
    nombre: str
    crs_original: str
    superficie_ha: float
    parcelas: list[ParcelaEnFinca]
    capa_catastro_estado: CapaEstado
    capa_catastro_motivo: str | None
    finca_4326: BaseGeometry


def analizar_finca(nombre: str, wkt_text: str, crs: str | None) -> AnalisisFincaResultado:
    geom_orig, crs_clean = validate_finca_input(wkt_text, crs)

    finca_area_m2 = area_m2(geom_orig, crs_clean)
    finca_superficie_ha = finca_area_m2 / 10_000.0
    finca_4326 = to_wgs84_lonlat(geom_orig, crs_clean)

    # En EPSG::4258 el bbox del WFS espera LAT_MIN,LON_MIN,LAT_MAX,LON_MAX
    min_lon, min_lat, max_lon, max_lat = finca_4326.bounds
    consulta = consultar_parcelas_bbox(min_lat, min_lon, max_lat, max_lon)

    parcelas_resultado: list[ParcelaEnFinca] = []

    if consulta.estado == "ok":
        for parcela in consulta.parcelas:
            inter_4326 = parcela.geometry_4258.intersection(finca_4326)
            if inter_4326.is_empty or inter_4326.area == 0.0:
                continue

            inter_area_m2 = area_m2(inter_4326, "EPSG:4326")
            if inter_area_m2 <= 1e-6:
                continue

            parcela_total_m2 = area_m2(parcela.geometry_4258, "EPSG:4326")
            ha_dentro = inter_area_m2 / 10_000.0
            pct_finca = (inter_area_m2 / finca_area_m2) * 100.0 if finca_area_m2 > 0 else 0.0
            pct_parcela = (
                (inter_area_m2 / parcela_total_m2) * 100.0 if parcela_total_m2 > 0 else 0.0
            )

            parcelas_resultado.append(
                ParcelaEnFinca(
                    refcat=parcela.refcat,
                    ha_dentro=round(ha_dentro, 4),
                    pct_finca=round(pct_finca, 2),
                    pct_parcela=round(pct_parcela, 2),
                    intersection_4326=inter_4326,
                )
            )

    return AnalisisFincaResultado(
        nombre=nombre,
        crs_original=crs_clean,
        superficie_ha=round(finca_superficie_ha, 4),
        parcelas=parcelas_resultado,
        capa_catastro_estado=consulta.estado,
        capa_catastro_motivo=consulta.motivo,
        finca_4326=finca_4326,
    )


def evaluar_parcela_referencia(refcat: str) -> dict[str, float | None]:
    consulta = consultar_parcela_por_refcat(refcat)
    if consulta.estado != "ok" or not consulta.parcelas:
        raise RuntimeError(
            f"No se pudo obtener la parcela {refcat} del Catastro: {consulta.motivo}"
        )

    parcela: ParcelaCatastro = consulta.parcelas[0]
    calculada_m2 = area_m2(parcela.geometry_4258, "EPSG:4326")

    return {
        "superficie_calculada_m2": round(calculada_m2, 2),
        "superficie_catastro_m2": (
            round(parcela.area_catastro_m2, 2) if parcela.area_catastro_m2 is not None else None
        ),
    }


def evaluar_finca_dudosa(wkt_text: str, crs: str | None) -> dict[str, Any]:
    try:
        validate_finca_input(wkt_text, crs)
        return {
            "aceptada": True,
            "superficie_ha": None,
            "motivo": None,
        }
    except ValidationError as exc:
        return {
            "aceptada": False,
            "superficie_ha": None,
            "motivo": str(exc),
        }