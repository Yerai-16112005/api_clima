# API Clima & Predicción de Confort

API REST modular desarrollada con **FastAPI** y **Scikit-Learn** para la gestión de registros meteorológicos históricos y la predicción de confort térmico al aire libre, tanto a partir de parámetros personalizados como mediante consulta en tiempo real a **Open-Meteo**.

## Arquitectura del Proyecto

```text
api_clima/
├── data/
│   ├── clima.json              # Histórico meteorológico generado por el ETL
│   └── modelo_clima.joblib     # Pipeline entrenado (StandardScaler + LogisticRegression)
├── src/
│   ├── api/
│   │   ├── routers/
│   │   │   ├── prediccion.py   # Inferencia ML (/predict) y clima en vivo (/clima/en-vivo)
│   │   │   └── registros.py    # Operaciones CRUD sobre registros históricos
│   │   ├── esquemas.py         # Modelos Pydantic de validación y respuesta
│   │   ├── main.py             # Punto de entrada FastAPI y gestión de lifespan
│   │   └── seguridad.py        # Autenticación mediante cabecera X-API-Key
│   └── pipelines/
│       ├── etl_clima.py        # Extracción y limpieza de datos meteorológicos
│       └── entrenar.py         # Entrenamiento y serialización del modelo ML
├── tests/
│   └── test_api.py             # Suite automatizada con pytest y TestClient
├── Dockerfile                  # Build multi-etapa (ETL + Entrenamiento + Tests + Runtime)
├── .dockerignore
├── .env.example
└── pyproject.toml
```

## Despliegue Rápido con Docker

La construcción de la imagen ejecuta automáticamente el pipeline ETL, el entrenamiento del modelo y la suite de tests antes de empaquetar el entorno de producción, leyendo `.env` de forma segura mediante *Build Secrets* sin incluirlo en las capas de la imagen:

1. **Configurar variables de entorno:**
   ```bash
   cp .env.example .env
   ```
   Edita `.env` y define tu clave secreta en `API_KEY`.

2. **Construir la imagen y levantar el contenedor:**
   ```bash
   docker build --secret id=env_file,src=.env -t api-clima:1.0 .
   docker run -d --name api-clima -p 8000:8000 --env-file .env api-clima:1.0
   ```

   Los datos viven dentro del contenedor y se pierden al eliminarlo. Para conservarlos, añade un volumen al comando `docker run`:
   ```bash
   docker run -d --name api-clima -p 8000:8000 --env-file .env -v api-clima-data:/app/data api-clima:1.0
   ```
   El volumen también conserva el modelo: reconstruir la imagen no actualiza los datos ni el modelo de un volumen ya existente.

* **Documentación interactiva (Swagger UI):** `http://127.0.0.1:8000/docs`
* **Documentación alternativa (ReDoc):** `http://127.0.0.1:8000/redoc`

## Mapa de Endpoints

| Método | Ruta | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Público | Estado del servicio, registros cargados y estado del modelo ML |
| `GET` | `/v1/registros` | Público | Listado paginado con filtros por ciudad y temperatura máxima |
| `GET` | `/v1/registros/{registro_id}` | Público | Consulta de un registro meteorológico por ID |
| `POST` | `/v1/registros` | `X-API-Key` | Creación de un nuevo registro meteorológico (`201`) |
| `PATCH` | `/v1/registros/{registro_id}` | `X-API-Key` | Actualización parcial de un registro existente (`200`) |
| `DELETE` | `/v1/registros/{registro_id}` | `X-API-Key` | Eliminación de un registro por ID (`204`) |
| `POST` | `/v1/predict` | Público | Predicción de confort (`apto_aire_libre` / `no_apto_aire_libre`) |
| `GET` | `/v1/clima/en-vivo` | Público | Consulta en tiempo real a Open-Meteo por `lat`/`lon` + predicción |

### Ejemplos de Uso

**Predicción de confort:**
```bash
curl -X POST "http://127.0.0.1:8000/v1/predict" \
  -H "Content-Type: application/json" \
  -d '{"temperatura": 24.5, "humedad": 45, "viento": 12}'
```

**Crear un registro protegido:**
```bash
curl -X POST "http://127.0.0.1:8000/v1/registros" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tu-clave-secreta" \
  -d '{"ciudad": "Madrid", "fecha": "2026-11-28T18:00", "temperatura": 19.5, "humedad": 50, "viento": 10}'
```

## Desarrollo Local (Sin Docker)

Requiere Python 3.12 o superior y [`uv`](https://docs.astral.sh/uv/).

1. **Instalar dependencias:**
   ```bash
   uv sync
   ```

2. **Configurar variables de entorno** (necesario para los endpoints protegidos y los tests):
   ```bash
   cp .env.example .env
   ```
   Edita `.env` y define tu clave en `API_KEY`.

3. **Ejecutar los pipelines de datos y entrenamiento:**
   ```bash
   uv run python src/pipelines/etl_clima.py
   uv run python src/pipelines/entrenar.py
   ```
   > El ETL sobrescribe `data/clima.json`, incluidos los registros creados o modificados desde la API.

4. **Arrancar el servidor en modo desarrollo:**
   ```bash
   uv run uvicorn src.api.main:app --reload
   ```

5. **Lanzar los tests** (en otra terminal si el servidor sigue en marcha):
   ```bash
   uv run pytest -v
   ```