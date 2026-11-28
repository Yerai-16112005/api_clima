import os
from unittest.mock import MagicMock, patch
import pytest
import requests
from fastapi.testclient import TestClient
from src.api.main import app
from src.api.routers import registros

API_KEY_VALIDA = os.getenv("API_KEY", "clave-secreta-clima-2026")
HEADERS_AUTH = {"X-API-Key": API_KEY_VALIDA}


@pytest.fixture(autouse=True)
def restaurar_datos_originales():
    """Garantiza que data/clima.json quede intacto tras cada test, incluso si falla."""
    contenido_original = (
        registros.RUTA_DATOS.read_text(encoding="utf-8")
        if registros.RUTA_DATOS.exists()
        else None
    )
    yield
    if contenido_original is not None:
        registros.RUTA_DATOS.write_text(contenido_original, encoding="utf-8")
    elif registros.RUTA_DATOS.exists():
        registros.RUTA_DATOS.unlink()


@pytest.fixture(scope="module")
def client():
    """Cliente de pruebas que ejecuta el lifespan (carga el modelo ML)."""
    with TestClient(app) as c:
        yield c


# 1. GET /health
def test_health_check(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    datos = resp.json()
    assert datos["status"] == "ok"
    assert isinstance(datos["registros"], int)
    assert datos["modelo_cargado"] is True


# 2. GET /v1/registros (paginación y filtros)
def test_listar_registros_paginado_y_filtros(client: TestClient):
    resp = client.get("/v1/registros", params={"limite": 5, "desplazamiento": 0})
    assert resp.status_code == 200
    lista = resp.json()
    assert isinstance(lista, list)
    assert len(lista) <= 5

    # Filtro por ciudad y temperatura máxima
    resp_filtrado = client.get(
        "/v1/registros",
        params={"ciudad": "Madrid", "temp_max": 35.0, "limite": 10},
    )
    assert resp_filtrado.status_code == 200
    for item in resp_filtrado.json():
        assert item["ciudad"].lower() == "madrid"
        assert item["temperatura"] <= 35.0


# 3. GET /v1/registros/{registro_id} (existente y 404)
def test_obtener_registro_detalle_y_404(client: TestClient):
    resp_ok = client.get("/v1/registros/1")
    assert resp_ok.status_code == 200
    assert resp_ok.json()["id"] == 1

    resp_404 = client.get("/v1/registros/999999")
    assert resp_404.status_code == 404


# 4, 5 y 6. Flujo CRUD completo: POST (201) -> PATCH (200) -> DELETE (204)
def test_ciclo_crud_registro_con_api_key(client: TestClient):
    nuevo_payload = {
        "ciudad": "TestCity",
        "fecha": "2026-11-28T12:00",
        "temperatura": 21.5,
        "humedad": 55,
        "viento": 10.0,
    }

    # POST /v1/registros -> 201 Created
    resp_post = client.post("/v1/registros", json=nuevo_payload, headers=HEADERS_AUTH)
    assert resp_post.status_code == 201
    creado = resp_post.json()
    registro_id = creado["id"]
    assert creado["ciudad"] == "TestCity"
    assert creado["temperatura"] == 21.5

    # PATCH /v1/registros/{id} -> modificación parcial con exclude_unset
    resp_patch = client.patch(
        f"/v1/registros/{registro_id}",
        json={"temperatura": 25.0},
        headers=HEADERS_AUTH,
    )
    assert resp_patch.status_code == 200
    actualizado = resp_patch.json()
    assert actualizado["temperatura"] == 25.0
    assert actualizado["ciudad"] == "TestCity"  # El resto no cambia

    # DELETE /v1/registros/{id} -> 204 No Content
    resp_delete = client.delete(
        f"/v1/registros/{registro_id}",
        headers=HEADERS_AUTH,
    )
    assert resp_delete.status_code == 204

    # Verificar que ya no existe
    resp_check = client.get(f"/v1/registros/{registro_id}")
    assert resp_check.status_code == 404


# Seguridad (401) y Validación (422)
def test_seguridad_api_key_y_validacion_pydantic(client: TestClient):
    payload_valido = {
        "ciudad": "Sevilla",
        "fecha": "2026-11-28T14:00",
        "temperatura": 22.0,
        "humedad": 50,
        "viento": 8.0,
    }

    # Sin cabecera X-API-Key -> 401
    resp_sin_key = client.post("/v1/registros", json=payload_valido)
    assert resp_sin_key.status_code == 401

    # Con X-API-Key incorrecta -> 401
    resp_mala_key = client.post(
        "/v1/registros",
        json=payload_valido,
        headers={"X-API-Key": "clave-falsa"},
    )
    assert resp_mala_key.status_code == 401

    # Datos absurdos (humedad > 100 y viento < 0) -> 422
    payload_absurdo = {
        "ciudad": "Sevilla",
        "fecha": "2026-11-28T14:00",
        "temperatura": 22.0,
        "humedad": 180,
        "viento": -15.0,
    }
    resp_422 = client.post("/v1/registros", json=payload_absurdo, headers=HEADERS_AUTH)
    assert resp_422.status_code == 422


# 7. POST /v1/predict
def test_predict_confort(client: TestClient):
    # Caso agradable -> apto_aire_libre
    resp_apto = client.post(
        "/v1/predict",
        json={"temperatura": 24.5, "humedad": 45, "viento": 12.0},
    )
    assert resp_apto.status_code == 200
    datos_apto = resp_apto.json()
    assert datos_apto["estado"] == "apto_aire_libre"
    assert 0.0 <= datos_apto["confianza"] <= 1.0

    # Caso extremo -> no_apto_aire_libre
    resp_no_apto = client.post(
        "/v1/predict",
        json={"temperatura": 4.0, "humedad": 95, "viento": 42.0},
    )
    assert resp_no_apto.status_code == 200
    assert resp_no_apto.json()["estado"] == "no_apto_aire_libre"


# 8. GET /v1/clima/en-vivo (éxito simulado y fallo de red 503)
def test_clima_en_vivo_ok_y_error_503(client: TestClient):
    respuesta_mock = MagicMock()
    respuesta_mock.raise_for_status.return_value = None
    respuesta_mock.json.return_value = {
        "current": {
            "temperature_2m": 22.3,
            "relative_humidity_2m": 50,
            "wind_speed_10m": 11.2,
        }
    }

    with patch("src.api.routers.prediccion.requests.get", return_value=respuesta_mock):
        resp = client.get("/v1/clima/en-vivo", params={"lat": 40.41, "lon": -3.70})
        assert resp.status_code == 200
        datos = resp.json()
        assert datos["temperatura"] == 22.3
        assert datos["humedad"] == 50
        assert datos["estado"] in ("apto_aire_libre", "no_apto_aire_libre")
        assert 0.0 <= datos["confianza"] <= 1.0

    # Simulación de caída de red o timeout -> 503 Service Unavailable
    with patch(
        "src.api.routers.prediccion.requests.get",
        side_effect=requests.Timeout("Timeout de conexión con Open-Meteo"),
    ):
        resp_503 = client.get("/v1/clima/en-vivo", params={"lat": 40.41, "lon": -3.70})
        assert resp_503.status_code == 503