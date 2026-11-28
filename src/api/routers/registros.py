from pathlib import Path
import json
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from src.api.esquemas import (
    RegistroClima,
    RegistroClimaActualizar,
    RegistroClimaCrear,
)
from src.api.seguridad import verificar_api_key

router = APIRouter(prefix="/v1/registros", tags=["Registros Meteorológicos"])

RUTA_DATOS = Path(__file__).resolve().parents[3] / "data" / "clima.json"


def leer_registros() -> list[dict]:
    if not RUTA_DATOS.exists():
        return []
    return json.loads(RUTA_DATOS.read_text(encoding="utf-8"))


def guardar_registros(registros: list[dict]) -> None:
    RUTA_DATOS.parent.mkdir(parents=True, exist_ok=True)
    RUTA_DATOS.write_text(
        json.dumps(registros, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


@router.get("", response_model=list[RegistroClima])
def listar_registros(
    ciudad: str | None = Query(default=None, description="Filtrar por ciudad"),
    temp_max: float | None = Query(default=None, description="Temperatura máxima en °C"),
    limite: int = Query(default=20, ge=1, le=200, description="Máximo de registros a devolver"),
    desplazamiento: int = Query(default=0, ge=0, description="Número de registros a saltar (offset)"),
):
    registros = leer_registros()

    if ciudad is not None:
        registros = [
            r for r in registros if r["ciudad"].lower() == ciudad.strip().lower()
        ]

    if temp_max is not None:
        registros = [r for r in registros if r["temperatura"] <= temp_max]

    return registros[desplazamiento : desplazamiento + limite]


@router.get("/{registro_id}", response_model=RegistroClima)
def obtener_registro(registro_id: int):
    registros = leer_registros()
    for registro in registros:
        if registro["id"] == registro_id:
            return registro

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No existe ningún registro con id={registro_id}",
    )


@router.post(
    "",
    response_model=RegistroClima,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verificar_api_key)],
)
def crear_registro(nuevo: RegistroClimaCrear):
    registros = leer_registros()
    siguiente_id = max((r["id"] for r in registros), default=0) + 1

    registro_guardado = {
        "id": siguiente_id,
        **nuevo.model_dump(),
    }
    registros.append(registro_guardado)
    guardar_registros(registros)
    return registro_guardado


@router.patch(
    "/{registro_id}",
    response_model=RegistroClima,
    dependencies=[Depends(verificar_api_key)],
)
def actualizar_registro(registro_id: int, datos: RegistroClimaActualizar):
    registros = leer_registros()

    for registro in registros:
        if registro["id"] == registro_id:
            cambios = datos.model_dump(exclude_unset=True)
            registro.update(cambios)
            guardar_registros(registros)
            return registro

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No existe ningún registro con id={registro_id}",
    )


@router.delete(
    "/{registro_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verificar_api_key)],
)
def eliminar_registro(registro_id: int):
    registros = leer_registros()
    nuevos_registros = [r for r in registros if r["id"] != registro_id]

    if len(nuevos_registros) == len(registros):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe ningún registro con id={registro_id}",
        )

    guardar_registros(nuevos_registros)
    return Response(status_code=status.HTTP_204_NO_CONTENT)