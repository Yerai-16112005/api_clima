import os
import secrets
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def verificar_api_key(api_key: str | None = Security(API_KEY_HEADER)) -> str:
    clave_esperada = os.getenv("API_KEY")

    if not clave_esperada:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY no configurada en el servidor",
        )

    if not api_key or not secrets.compare_digest(api_key, clave_esperada):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key invalida o ausente en la cabecera X-API-Key",
        )
    
    return api_key