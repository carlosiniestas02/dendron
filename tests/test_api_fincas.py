LOS_PINAREJOS_PAYLOAD = {
    "nombre": "Los Pinarejos",
    "geometria": (
        "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, "
        "578228.48 4456065.50, 578008.48 4456065.50, "
        "578008.48 4456265.50, 577778.48 4456265.50, "
        "577778.48 4455865.50))"
    ),
    "crs": "EPSG:23030",
}


def test_post_y_get_fincas_flujo_completo(client):
    test_client, _ = client

    resp_post = test_client.post("/fincas", json=LOS_PINAREJOS_PAYLOAD)
    assert resp_post.status_code == 201
    creada = resp_post.json()
    assert creada["nombre"] == "Los Pinarejos"
    assert creada["superficie_ha"] == 13.6
    assert "id" in creada

    resp_list = test_client.get("/fincas")
    assert resp_list.status_code == 200
    lista = resp_list.json()
    assert len(lista) == 1
    assert lista[0]["id"] == creada["id"]
    assert lista[0]["superficie_ha"] == 13.6

    resp_detail = test_client.get(f"/fincas/{creada['id']}")
    assert resp_detail.status_code == 200
    detalle = resp_detail.json()
    assert detalle["id"] == creada["id"]
    assert any(c["capa"] == "catastro" and c["estado"] == "ok" for c in detalle["capas"])


def test_post_finca_invalida_devuelve_4xx(client):
    test_client, _ = client

    sin_crs = {**LOS_PINAREJOS_PAYLOAD, "crs": None}
    resp = test_client.post("/fincas", json=sin_crs)
    assert 400 <= resp.status_code < 500
    assert "detail" in resp.json()


def test_get_finca_no_existente_devuelve_404(client):
    test_client, _ = client

    resp = test_client.get("/fincas/99999")
    assert resp.status_code == 404
    assert "detail" in resp.json()


def test_post_finca_guarda_con_capa_fallida_si_catastro_cae(client):
    test_client, state = client
    state.mode = "error_500"

    resp = test_client.post("/fincas", json=LOS_PINAREJOS_PAYLOAD)
    assert resp.status_code == 201
    data = resp.json()
    assert data["superficie_ha"] == 13.6
    capa_catastro = next(c for c in data["capas"] if c["capa"] == "catastro")
    assert capa_catastro["estado"] == "fallida"
    assert capa_catastro["motivo"]


def test_post_rechaza_geometria_que_no_es_poligonal(client):
    test_client, _ = client
    payload = {
        "nombre": "Entrada no poligonal",
        "geometria": "POINT (1 2)",
        "crs": "EPSG:25830",
    }

    response = test_client.post("/fincas", json=payload)
    assert response.status_code == 400
    assert "detail" in response.json()
    assert "Polygon o MultiPolygon" in response.json()["detail"]
