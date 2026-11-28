from fastapi import APIRouter, HTTPException, Query, Request, status
import requests
from src.api.esquemas import (
    EntradaPrediccion,
    SalidaClimaEnVivo,
    SalidaPrediccion,
)

router = APIRouter(prefix="/v1", tags=["Predicción y Clima en Vivo"])

URL_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"


def ejecutar_inferencia(modelo, temperatura: float, humedad: int, viento: float) -> dict:
    if modelo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El modelo de Machine Learning no está cargado en el servidor",
        )

    muestra = [[temperatura, humedad, viento]]
    clase_predicha = int(modelo.predict(muestra)[0])
    probabilidades = modelo.predict_proba(muestra)[0]
    confianza = round(float(probabilidades[clase_predicha]), 2)

    estado = "apto_aire_libre" if clase_predicha == 1 else "no_apto_aire_libre"
    return {
        "estado": estado,
        "confianza": confianza,
    }


@router.post("/predict", response_model=SalidaPrediccion)
def predecir_confort(entrada: EntradaPrediccion, request: Request):
    modelo = getattr(request.app.state, "modelo", None)
    return ejecutar_inferencia(
        modelo=modelo,
        temperatura=entrada.temperatura,
        humedad=entrada.humedad,
        viento=entrada.viento,
    )


@router.get("/clima/en-vivo", response_model=SalidaClimaEnVivo)
def clima_en_vivo(
    request: Request,
    lat: float = Query(..., ge=-90.0, le=90.0, examples=[40.41], description="Latitud"),
    lon: float = Query(..., ge=-180.0, le=180.0, examples=[-3.70], description="Longitud"),
):
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
    }

    try:
        resp = requests.get(URL_OPEN_METEO, params=params, timeout=5)
        resp.raise_for_status()
        datos_actuales = resp.json().get("current", {})
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Error de red al consultar Open-Meteo: {exc}",
        ) from exc

    if not datos_actuales:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Open-Meteo devolvió una respuesta vacía sin datos actuales",
        )

    temperatura = round(float(datos_actuales["temperature_2m"]), 1)
    humedad = int(datos_actuales["relative_humidity_2m"])
    viento = round(float(datos_actuales["wind_speed_10m"]), 1)

    modelo = getattr(request.app.state, "modelo", None)
    prediccion = ejecutar_inferencia(
        modelo=modelo,
        temperatura=temperatura,
        humedad=humedad,
        viento=viento,
    )

    return {
        "lat": lat,
        "lon": lon,
        "temperatura": temperatura,
        "humedad": humedad,
        "viento": viento,
        **prediccion,
    }