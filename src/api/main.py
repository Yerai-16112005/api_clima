from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, Request
import joblib
from src.api.esquemas import HealthResponse
from src.api.routers import prediccion, registros

# Carga las variables definidas en .env si el archivo existe
load_dotenv()

RUTA_MODELO = Path(__file__).resolve().parents[2] / "data" / "modelo_clima.joblib"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if RUTA_MODELO.exists():
        app.state.modelo = joblib.load(RUTA_MODELO)
    else:
        app.state.modelo = None
    yield
    app.state.modelo = None


app = FastAPI(
    title="API Meteorológica y Predicción de Confort",
    description="API REST para consulta histórica, ingesta segura y predicción ML en tiempo real.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse, tags=["Monitorización"])
def health_check(request: Request):
    total_registros = len(registros.leer_registros())
    modelo_cargado = getattr(request.app.state, "modelo", None) is not None
    return {
        "status": "ok",
        "registros": total_registros,
        "modelo_cargado": modelo_cargado,
    }


app.include_router(registros.router)
app.include_router(prediccion.router)