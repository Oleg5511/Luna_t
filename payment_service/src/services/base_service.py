import abc
import json
from http import HTTPStatus
from typing import Optional, Dict, Any

import httpx
from fastapi import HTTPException

from core.logger import get_logger
from db.data_access_level import PostgresService

logger = get_logger()

class BaseService:
    provider_name = None
    _instances: dict[str, "BaseService"] = {}

    def __init__(self,postgres_service: PostgresService,):
        self.postgres_service = postgres_service

    async def post_request(
            self,
            url: str,
            method: str = "POST",
            headers: Optional[Dict[str, str]] = None,
            body: Optional[Dict[str, Any]] = None,
            params: Optional[Dict[str, Any]] = None,
            timeout: int = 10
    ):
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
                curl_parts.append(f"-d '{json.dumps(body, ensure_ascii=False)}'")
            if params:
                param_str = '&'.join(f"{k}={v}" for k, v in params.items())
                url += f"?{param_str}"

            curl_command = " ".join(curl_parts)
            logger.debug("CURL command: %s", curl_command)

            async with httpx.AsyncClient(timeout=timeout) as client:
                request_method = getattr(client, method.lower(), None)
                if not request_method:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                response = await request_method(url, headers=headers, json=body, params=params)

            return response, curl_command
        except Exception as e:
            logger.exception(f'{e}')
            raise HTTPException(status_code=HTTPStatus.FORBIDDEN, detail="Post order error")


    async def get_request(
            self,
            url: str,
            headers: Optional[Dict[str, str]] = None,
            params: Optional[Dict[str, Any]] = None,
            timeout: int = 10
    ):
        try:
            headers = headers or {}
            params = params or {}

            # Формирование curl-запроса для отладки
            param_str = '&'.join(f"{k}={v}" for k, v in params.items())
            full_url = f"{url}?{param_str}" if params else url

            curl_parts = [
                f"curl -X GET {full_url}",
                *[f"-H '{key}: {value}'" for key, value in headers.items()],
            ]

            curl_command = " ".join(curl_parts)
            logger.debug("CURL command: %s", curl_command)

            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url, headers=headers, params=params)

            return response, curl_command

        except Exception as e:
            logger.exception(f'{e}')
            raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail="GET request error")

