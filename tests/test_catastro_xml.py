from geo.catastro import consultar_parcela_por_refcat, consultar_parcelas_bbox


def test_catastro_estado_ok(fake_catastro_url, monkeypatch):
    url, state = fake_catastro_url
    state.mode = "ok"
    monkeypatch.setenv("CATASTRO_WFS_URL", url)

    res = consultar_parcela_por_refcat("27023A14100219")
    assert res.estado == "ok"
    assert len(res.parcelas) == 1
    assert res.parcelas[0].refcat == "27023A14100219"
    assert res.parcelas[0].area_catastro_m2 == 18409.0


def test_catastro_estado_vacio(fake_catastro_url, monkeypatch):
    url, state = fake_catastro_url
    state.mode = "vacio"
    monkeypatch.setenv("CATASTRO_WFS_URL", url)

    res = consultar_parcelas_bbox(40.23, -1.86, 40.25, -1.84)
    assert res.estado == "vacio"
    assert res.parcelas == []


def test_catastro_estado_fallida(monkeypatch):
    monkeypatch.setenv("CATASTRO_WFS_URL", "http://127.0.0.1:9/wfs")
    monkeypatch.setenv("CATASTRO_WFS_TIMEOUT", "0.5")

    res = consultar_parcelas_bbox(40.23, -1.86, 40.25, -1.84)
    assert res.estado == "fallida"
    assert res.motivo