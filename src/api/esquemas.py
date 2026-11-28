from pydantic import BaseModel, Field


class RegistroClima(BaseModel):
    id: int
    ciudad: str
    fecha: str
    temperatura: float
    humedad: int
    viento: float


class RegistroClimaCrear(BaseModel):
    ciudad: str = Field(..., min_length=2, max_length=50, examples=["Cadiz"])
    fecha: str = Field(..., examples=["2026-11-28T10:00"])
    temperatura: float = Field(..., ge=-50.0, le=60.0, examples=[18.5])
    humedad: int = Field(..., ge=0, le=100, examples=[62])
    viento: float = Field(..., ge=0.0, le=200.0, examples=[9.5])


class RegistroClimaActualizar(BaseModel):
    ciudad: str | None = Field(default=None, min_length=2, max_length=50)
    fecha: str | None = Field(default=None)
    temperatura: float | None = Field(default=None, ge=-50.0, le=60.0)
    humedad: int | None = Field(default=None, ge=0, le=100)
    viento: float | None = Field(default=None, ge=0.0, le=200.0)


class EntradaPrediccion(BaseModel):
    temperatura: float = Field(..., ge=-50.0, le=60.0, examples=[24.5])
    humedad: int = Field(..., ge=0, le=100, examples=[45])
    viento: float = Field(..., ge=0.0, le=200.0, examples=[12.0])


class SalidaPrediccion(BaseModel):
    estado: str = Field(..., examples=["apto_aire_libre"])
    confianza: float = Field(..., examples=[0.94])


class SalidaClimaEnVivo(BaseModel):
    lat: float
    lon: float
    temperatura: float
    humedad: int
    viento: float
    estado: str
    confianza: float


class HealthResponse(BaseModel):
    status: str
    registros: int
    modelo_cargado: bool