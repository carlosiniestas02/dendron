import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.db import Base, get_db
from api.main import app

XML_OK_PARCELA = """<?xml version="1.0" encoding="UTF-8"?>
<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0"
                       xmlns:cp="http://inspire.ec.europa.eu/schemas/cp/4.0"
                       xmlns:gml="http://www.opengis.net/gml/3.2">
  <wfs:member>
    <cp:CadastralParcel gml:id="ES.SDGC.CP.16255A50900042">
      <cp:areaValue uom="m2">6885</cp:areaValue>
      <cp:nationalCadastralReference>16255A50900042</cp:nationalCadastralReference>
      <cp:geometry>
        <gml:Polygon srsName="urn:ogc:def:crs:EPSG::4258">
          <gml:exterior>
            <gml:LinearRing>
              <gml:posList srsDimension="2">
                40.2350 -1.8550
                40.2350 -1.8450
                40.2400 -1.8450
                40.2400 -1.8550
                40.2350 -1.8550
              </gml:posList>
            </gml:LinearRing>
          </gml:exterior>
        </gml:Polygon>
      </cp:geometry>
    </cp:CadastralParcel>
  </wfs:member>
</wfs:FeatureCollection>
"""

XML_VACIO = """<?xml version="1.0" encoding="UTF-8"?>
<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0">
  <wfs:boundedBy><gml:Null xmlns:gml="http://www.opengis.net/gml/3.2">No records founded</gml:Null></wfs:boundedBy>
</wfs:FeatureCollection>
"""


class FakeCatastroState:
    mode = "ok"  # "ok" | "vacio" | "error_500"


@pytest.fixture(scope="session")
def fake_catastro_url():
    state = FakeCatastroState()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)

            if state.mode == "error_500":
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Internal Catastro Error")
                return

            if state.mode == "vacio":
                body = XML_VACIO.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/xml; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            # Si piden una parcela concreta o bbox en modo ok
            refcat_filter = qs.get("cql_filter", [""])[0]
            xml_text = XML_OK_PARCELA
            if "27023A14100219" in self.path:
                xml_text = XML_OK_PARCELA.replace("16255A50900042", "27023A14100219").replace(
                    '<cp:areaValue uom="m2">6885</cp:areaValue>',
                    '<cp:areaValue uom="m2">18409</cp:areaValue>',
                )

            body = xml_text.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/xml; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    yield f"http://127.0.0.1:{port}/wfs", state

    server.shutdown()
    server.server_close()


@pytest.fixture()
def client(fake_catastro_url, monkeypatch):
    url, state = fake_catastro_url
    state.mode = "ok"
    monkeypatch.setenv("CATASTRO_WFS_URL", url)

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c, state
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)