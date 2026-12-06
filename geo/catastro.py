import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Literal

import requests
from shapely.geometry import Polygon

DEFAULT_CATASTRO_WFS_URL = "http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx"
CapaEstado = Literal["ok", "vacio", "fallida"]


@dataclass
class ParcelaCatastro:
    refcat: str
    area_catastro_m2: float | None
    geometry_4258: Polygon


@dataclass
class ResultadoConsultaCatastro:
    estado: CapaEstado
    motivo: str | None
    parcelas: list[ParcelaCatastro]


def get_catastro_wfs_url() -> str:
    url = os.getenv("CATASTRO_WFS_URL", "").strip()
    return url if url else DEFAULT_CATASTRO_WFS_URL


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _find_first_text(elem: ET.Element, target_local_name: str) -> str | None:
    for node in elem.iter():
        if _local_name(node.tag) == target_local_name and node.text and node.text.strip():
            return node.text.strip()
    return None


def _parse_pos_list_to_polygon(pos_list_text: str) -> Polygon | None:
    tokens = pos_list_text.strip().split()
    if len(tokens) < 6 or len(tokens) % 2 != 0:
        return None

    # En EPSG::4258 el WFS devuelve pares (latitud, longitud); invertimos a (lon, lat)
    coords_lon_lat: list[tuple[float, float]] = []
    for i in range(0, len(tokens), 2):
        lat = float(tokens[i])
        lon = float(tokens[i + 1])
        coords_lon_lat.append((lon, lat))

    if coords_lon_lat[0] != coords_lon_lat[-1]:
        coords_lon_lat.append(coords_lon_lat[0])

    if len(coords_lon_lat) < 4:
        return None

    poly = Polygon(coords_lon_lat)
    if poly.is_empty or not poly.is_valid:
        return None
    return poly


def parse_catastro_xml(xml_text: str) -> ResultadoConsultaCatastro:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        return ResultadoConsultaCatastro(
            estado="fallida",
            motivo=f"La respuesta del Catastro no es un XML válido: {exc}",
            parcelas=[],
        )

    root_name = _local_name(root.tag)
    if root_name == "ExceptionReport":
        texto_completo = " ".join(root.itertext()).strip()
        if "No records founded" in texto_completo:
            return ResultadoConsultaCatastro(
                estado="vacio",
                motivo="No hay parcelas catastrales en la zona consultada.",
                parcelas=[],
            )
        return ResultadoConsultaCatastro(
            estado="fallida",
            motivo=f"Error devuelto por el servicio del Catastro: {texto_completo or 'ExceptionReport'}",
            parcelas=[],
        )

    parcelas: list[ParcelaCatastro] = []
    for elem in root.iter():
        if _local_name(elem.tag) == "CadastralParcel":
            refcat = _find_first_text(elem, "nationalCadastralReference")
            area_raw = _find_first_text(elem, "areaValue")
            pos_list_raw = _find_first_text(elem, "posList")

            if not refcat or not pos_list_raw:
                continue

            try:
                poly = _parse_pos_list_to_polygon(pos_list_raw)
            except ValueError:
                continue

            if poly is None:
                continue

            area_m2_val: float | None = None
            if area_raw is not None:
                try:
                    area_m2_val = float(area_raw)
                except ValueError:
                    area_m2_val = None

            parcelas.append(
                ParcelaCatastro(
                    refcat=refcat,
                    area_catastro_m2=area_m2_val,
                    geometry_4258=poly,
                )
            )

    if not parcelas:
        return ResultadoConsultaCatastro(
            estado="vacio",
            motivo="No se encontraron parcelas en la respuesta del Catastro.",
            parcelas=[],
        )

    return ResultadoConsultaCatastro(estado="ok", motivo=None, parcelas=parcelas)


def consultar_parcelas_bbox(
    lat_min: float,
    lon_min: float,
    lat_max: float,
    lon_max: float,
    timeout: float = 15.0,
) -> ResultadoConsultaCatastro:
    base_url = get_catastro_wfs_url()
    params = {
        "service": "wfs",
        "version": "2",
        "request": "getfeature",
        "typenames": "cp:CadastralParcel",
        "srsname": "EPSG::4258",
        "bbox": f"{lat_min},{lon_min},{lat_max},{lon_max}",
    }

    try:
        resp = requests.get(base_url, params=params, timeout=timeout)
    except requests.RequestException as exc:
        return ResultadoConsultaCatastro(
            estado="fallida",
            motivo=f"No se pudo conectar con el servicio del Catastro: {exc}",
            parcelas=[],
        )

    if resp.status_code != 200:
        return ResultadoConsultaCatastro(
            estado="fallida",
            motivo=f"El servicio del Catastro devolvió el código HTTP {resp.status_code}.",
            parcelas=[],
        )

    return parse_catastro_xml(resp.text)


def consultar_parcela_por_refcat(refcat: str, timeout: float = 15.0) -> ResultadoConsultaCatastro:
    base_url = get_catastro_wfs_url()
    params = {
        "service": "wfs",
        "version": "2",
        "request": "getfeature",
        "STOREDQUERIE_ID": "GetParcel",
        "srsname": "EPSG::4258",
        "refcat": refcat.strip(),
    }

    try:
        resp = requests.get(base_url, params=params, timeout=timeout)
    except requests.RequestException as exc:
        return ResultadoConsultaCatastro(
            estado="fallida",
            motivo=f"No se pudo consultar la parcela {refcat} en el Catastro: {exc}",
            parcelas=[],
        )

    if resp.status_code != 200:
        return ResultadoConsultaCatastro(
            estado="fallida",
            motivo=f"El Catastro devolvió HTTP {resp.status_code} al consultar {refcat}.",
            parcelas=[],
        )

    return parse_catastro_xml(resp.text)