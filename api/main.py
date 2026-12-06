from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, status, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from shapely.geometry import mapping
from sqlalchemy.orm import Session

from api.db import FincaModel, get_db, init_db
from api.schemas import FincaCreateRequest, FincaDetailOut, FincaListItem
from geo.analisis import analizar_finca
from geo.validacion import ValidationError


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Dendron - API Gestión Forestal", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    primer_error = exc.errors()[0] if exc.errors() else {}
    campo = ".".join(str(loc) for loc in primer_error.get("loc", []) if loc != "body")
    msg = primer_error.get("msg", "Datos de entrada no válidos.")
    detalle = f"Error en '{campo}': {msg}" if campo else msg
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": detalle})


def _build_parcelas_feature_collection(resultado) -> dict[str, Any]:
    features = []
    for p in resultado.parcelas:
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "refcat": p.refcat,
                    "ha_dentro": p.ha_dentro,
                    "pct_finca": p.pct_finca,
                    "pct_parcela": p.pct_parcela,
                },
                "geometry": mapping(p.intersection_4326),
            }
        )
    return {"type": "FeatureCollection", "features": features}


def _to_detail_out(finca: FincaModel) -> FincaDetailOut:
    return FincaDetailOut(
        id=finca.id,
        nombre=finca.nombre,
        superficie_ha=finca.superficie_ha,
        parcelas=finca.parcelas,
        capas=finca.capas,
        finca_geojson=finca.finca_geojson,
        parcelas_geojson=finca.parcelas_geojson,
    )


@app.post("/fincas", response_model=FincaDetailOut, status_code=status.HTTP_201_CREATED)
def crear_finca(payload: FincaCreateRequest, db: Session = Depends(get_db)):
    nombre_limpio = payload.nombre.strip()
    if not nombre_limpio:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre de la finca no puede estar vacío.",
        )

    try:
        resultado = analizar_finca(
            nombre=nombre_limpio,
            wkt_text=payload.geometria,
            crs=payload.crs,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se pudo procesar la geometría o el sistema de coordenadas: {exc}",
        ) from exc

    parcelas_data = [
        {
            "refcat": p.refcat,
            "ha_dentro": p.ha_dentro,
            "pct_finca": p.pct_finca,
            "pct_parcela": p.pct_parcela,
        }
        for p in resultado.parcelas
    ]

    capas_data = [
        {
            "capa": "catastro",
            "estado": resultado.capa_catastro_estado,
            "motivo": resultado.capa_catastro_motivo,
        }
    ]

    finca_geojson = {
        "type": "Feature",
        "properties": {"nombre": nombre_limpio, "superficie_ha": resultado.superficie_ha},
        "geometry": mapping(resultado.finca_4326),
    }
    parcelas_geojson = _build_parcelas_feature_collection(resultado)

    nueva_finca = FincaModel(
        nombre=nombre_limpio,
        crs_original=resultado.crs_original,
        superficie_ha=resultado.superficie_ha,
        parcelas=parcelas_data,
        capas=capas_data,
        finca_geojson=finca_geojson,
        parcelas_geojson=parcelas_geojson,
    )
    db.add(nueva_finca)
    db.commit()
    db.refresh(nueva_finca)

    return _to_detail_out(nueva_finca)


@app.get("/fincas", response_model=list[FincaListItem])
def listar_fincas(db: Session = Depends(get_db)):
    fincas = db.query(FincaModel).order_by(FincaModel.id.desc()).all()
    return [
        FincaListItem(id=f.id, nombre=f.nombre, superficie_ha=f.superficie_ha)
        for f in fincas
    ]


@app.get("/fincas/{finca_id}", response_model=FincaDetailOut)
def obtener_finca(finca_id: int, db: Session = Depends(get_db)):
    finca = db.query(FincaModel).filter(FincaModel.id == finca_id).first()
    if not finca:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe ninguna finca con id {finca_id}.",
        )
    return _to_detail_out(finca)


@app.delete("/fincas/{finca_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_finca(finca_id: int, db: Session = Depends(get_db)) -> Response:
    finca = db.query(FincaModel).filter(FincaModel.id == finca_id).first()
    if finca is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finca no encontrada",
        )

    db.delete(finca)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)