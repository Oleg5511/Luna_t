import functools
import ipaddress
import json
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx
from itertools import cycle
from fastapi import HTTPException
from starlette.requests import Request

from core.logger import get_logger, timed
from core.settings import get_settings
from db.data_access_level import postgres_service

config = get_settings()
logger = get_logger()


async def post_request(
        url: str,
        method: str = "POST",
        headers: dict[str, str] | None = None,
        body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: int = 10,
):
    """Отправка Post запросов"""
    try:
        headers = headers or {}
        body = body or {}
        params = params or {}

        # Формирование curl-запроса для отладки
        curl_parts = [
            f"curl -X {method.upper()} {url}",
            *[f"-H '{key}: {value}'" for key, value in headers.items()],
        ]
        if body:
            if isinstance(body, (str, bytes)):
                curl_parts.append(f"-d '{body}'")
            else:
                curl_parts.append(f"-d '{json.dumps(body, ensure_ascii=False)}'")
        if params:
            param_str = "&".join(f"{k}={v}" for k, v in params.items())
            url += f"?{param_str}"

        curl_command = " ".join(curl_parts)
        logger.debug("CURL command: %s", curl_command)

        async with httpx.AsyncClient(timeout=timeout) as client:
            request_method = getattr(client, method.lower(), None)
            if not request_method:
                raise ValueError(f"Unsupported HTTP method: {method}")
            response = await request_method(
                url, headers=headers, json=body, params=params
            )

        return response, curl_command
    except Exception as e:
        logger.exception(f"{e}")
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN, detail=f"Post order error on {url}"
        )

