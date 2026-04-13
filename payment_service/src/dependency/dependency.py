from fastapi import Depends, Header, HTTPException


def api_key_dependency(x_api_key: str = Header(alias="X-API-Key")):
    if x_api_key != "secret-key": # Тут из сервиса ААА нужно будет брать
        raise HTTPException(status_code=401, detail="Invalid API Key")


def idempotency_key_header(idempotency_key: str = Header(alias="Idempotency-Key")):
    stripped = (idempotency_key or "").strip()
    if not stripped:
        raise HTTPException(status_code=422, detail="Idempotency-Key header is required")
    return stripped