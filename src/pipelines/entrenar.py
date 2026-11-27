import json
import logging
from pathlib import Path
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
RUTA_DATOS = RAIZ_PROYECTO / "data" / "clima.json"
RUTA_MODELO = RAIZ_PROYECTO / "data" / "modelo_clima.joblib"


def etiquetar_confort(registro: dict) -> int:
    """
    Devuelve 1 (agradable) si temperatura >= 11°C, humedad <= 75% y viento <= 15 km/h.
    En caso contrario devuelve 0 (desfavorable).
    """
    temp_ok = registro["temperatura"] >= 11.0
    hum_ok = registro["humedad"] <= 75
    viento_ok = registro["viento"] <= 15.0
    return int(temp_ok and hum_ok and viento_ok)


def cargar_dataset(ruta: Path) -> tuple[list[list[float]], list[int]]:
    if not ruta.exists():
        raise FileNotFoundError(f"No se encuentra {ruta}. Ejecuta primero etl_clima.py.")

    registros = json.loads(ruta.read_text(encoding="utf-8"))
    X = [[r["temperatura"], r["humedad"], r["viento"]] for r in registros]
    y = [etiquetar_confort(r) for r in registros]
    return X, y


def entrenar_modelo() -> None:
    logger.info(f"Cargando dataset desde {RUTA_DATOS}...")
    X, y = cargar_dataset(RUTA_DATOS)

    positivos = sum(y)
    logger.info(f"Registros totales: {len(y)} (Agradable=1: {positivos}, Desfavorable=0: {len(y) - positivos})")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(random_state=42)),
    ])

    pipeline.fit(X_train, y_train)
    precision = pipeline.score(X_test, y_test)
    logger.info(f"Precisión (accuracy) en test: {precision:.2%}")

    RUTA_MODELO.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, RUTA_MODELO)
    logger.info(f"Modelo guardado correctamente en {RUTA_MODELO}")


if __name__ == "__main__":
    entrenar_modelo()