from typing import Any, Literal
from pydantic import BaseModel, Field


class FincaCreateRequest(BaseModel):
    nombre: str = Field(..., min_length=1, description="Nombre de la finca")
    geometria: str = Field(..., min_length=1, description="Geometría en formato WKT")
    crs: str | None = Field(default=None, description="Sistema de coordenadas (ej. EPSG:23030)")


class ParcelaOut(BaseModel):
    refcat: str
    ha_dentro: float
    pct_finca: float
    pct_parcela: float


class CapaOut(BaseModel):
    capa: str
    estado: Literal["ok", "vacio", "fallida"]
    motivo: str | None = None


class FincaListItem(BaseModel):
    id: int
    nombre: str
    superficie_ha: float


class FincaDetailOut(BaseModel):
    id: int
    nombre: str
    superficie_ha: float
    parcelas: list[ParcelaOut]
    capas: list[CapaOut]
    finca_geojson: dict[str, Any] | None = None
    parcelas_geojson: dict[str, Any] | None = None