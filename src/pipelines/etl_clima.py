import json
import logging
from pathlib import Path
import requests

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

URL_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"

CIUDADES = [
    {"nombre": "Madrid", "lat": 40.4168, "lon": -3.7038},
    {"nombre": "Barcelona", "lat": 41.3851, "lon": 2.1734},
    {"nombre": "Sevilla", "lat": 37.3891, "lon": -5.9845},
    {"nombre": "Bilbao", "lat": 43.2630, "lon": -2.9350},
    {"nombre": "Valencia", "lat": 39.4699, "lon": -0.3763},
    {"nombre": "Salamanca", "lat": 40.9701, "lon": -5.6635},
    {"nombre": "Cadiz", "lat": 36.5267, "lon": -6.2891},   
]

# Ruta absoluta hacia /data/clima.json independientemente de desde dónde se ejecute el script
RUTA_SALIDA = Path(__file__).resolve().parents[2] / "data" / "clima.json"


def extraer_ciudad(ciudad: dict) -> dict:
    params = {
        "latitude": ciudad["lat"],
        "longitude": ciudad["lon"],
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "past_days": 1,
        "forecast_days": 0,
        "timezone": "Europe/Madrid",
    }
    resp = requests.get(URL_OPEN_METEO, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()


def transformar(nombre_ciudad: str, datos_crudos: dict, id_inicial: int) -> list[dict]:
    horario = datos_crudos.get("hourly", {})
    horas = horario.get("time", [])
    temperaturas = horario.get("temperature_2m", [])
    humedades = horario.get("relative_humidity_2m", [])
    vientos = horario.get("wind_speed_10m", [])

    registros_limpios = []
    id_actual = id_inicial

    for fecha, temp, hum, viento in zip(horas, temperaturas, humedades, vientos):
        if temp is None or hum is None or viento is None:
            continue

        registros_limpios.append({
            "id": id_actual,
            "ciudad": nombre_ciudad,
            "fecha": fecha,
            "temperatura": round(float(temp), 1),
            "humedad": int(hum),
            "viento": round(float(viento), 1),
        })
        id_actual += 1

    return registros_limpios


def ejecutar_etl() -> None:
    dataset_completo = []
    siguiente_id = 1

    for ciudad in CIUDADES:
        try:
            logger.info(f"Extrayendo datos meteorológicos de {ciudad['nombre']}...")
            crudo = extraer_ciudad(ciudad)
            limpios = transformar(ciudad["nombre"], crudo, siguiente_id)
            dataset_completo.extend(limpios)
            siguiente_id += len(limpios)
        except requests.RequestException as exc:
            logger.error(f"Error al consultar Open-Meteo para {ciudad['nombre']}: {exc}")

    RUTA_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    RUTA_SALIDA.write_text(
        json.dumps(dataset_completo, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info(f"ETL finalizado: {len(dataset_completo)} registros guardados en {RUTA_SALIDA}")


if __name__ == "__main__":
    ejecutar_etl()