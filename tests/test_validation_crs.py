import pytest
from shapely import wkt

from scripts.run_parte_a import FINCA_DUDOSA_WKT
from geo.analisis import evaluar_finca_dudosa
from geo.crs import area_ha
from geo.validacion import ValidationError, validate_finca_input

LOS_PINAREJOS_WKT = (
    "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, "
    "578228.48 4456065.50, 578008.48 4456065.50, "
    "578008.48 4456265.50, 577778.48 4456265.50, "
    "577778.48 4455865.50))"
)

FINCA_DUDOSA_WKT = (
    "POLYGON ((578000 4456000, 578300 4456300, "
    "578300 4456000, 578000 4456300, 578000 4456000))"
)


def test_rechaza_sin_crs():
    with pytest.raises(ValidationError):
        validate_finca_input(LOS_PINAREJOS_WKT, None)

    res_dudosa = evaluar_finca_dudosa(FINCA_DUDOSA_WKT, crs=None)
    assert res_dudosa["aceptada"] is False
    assert res_dudosa["superficie_ha"] is None
    assert res_dudosa["motivo"]


def test_rechaza_geometria_autointersectada_sin_reparar():
    with pytest.raises(ValidationError):
        validate_finca_input(FINCA_DUDOSA_WKT, "EPSG:23030")


def test_superficie_los_pinarejos_13_6_ha():
    geom, crs = validate_finca_input(LOS_PINAREJOS_WKT, "EPSG:23030")
    ha = round(area_ha(geom, crs), 4)
    assert ha == 13.6


def test_rechaza_geometrias_que_no_son_poligonos():
    with pytest.raises(ValidationError, match="Polygon o MultiPolygon"):
        validate_finca_input("POINT (1 2)", "EPSG:25830")

    with pytest.raises(ValidationError, match="Polygon o MultiPolygon"):
        validate_finca_input("LINESTRING (0 0, 1 1)", "EPSG:25830")


def test_rechaza_crs_no_reconocido():
    with pytest.raises(ValidationError, match="no es reconocido"):
        validate_finca_input(LOS_PINAREJOS_WKT, "EPSG:999999")


def test_rechaza_poligono_sin_superficie():
    wkt_sin_area = "POLYGON ((0 0, 1 1, 2 2, 0 0))"
    with pytest.raises(ValidationError):
        validate_finca_input(wkt_sin_area, "EPSG:25830")


def test_acepta_multipolygon():
    multipolygon_wkt = (
        "MULTIPOLYGON (((0 0, 2 0, 2 2, 0 2, 0 0)), "
        "((4 4, 6 4, 6 6, 4 6, 4 4)))"
    )
    geom, crs = validate_finca_input(multipolygon_wkt, "EPSG:25830")
    assert geom.geom_type == "MultiPolygon"
    assert crs == "EPSG:25830"


def test_wkt_finca_dudosa_del_script_coincide_con_el_enunciado():
    wkt_esperado = (
        "POLYGON ((578000 4456000, 578300 4456300, "
        "578300 4456000, 578000 4456300, 578000 4456000))"
    )
    assert FINCA_DUDOSA_WKT == wkt_esperado
    assert not wkt.loads(FINCA_DUDOSA_WKT).is_valid
