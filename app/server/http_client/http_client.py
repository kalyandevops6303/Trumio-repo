from dataclasses import dataclass
from typing import Any, Optional

import httpx
from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder


@dataclass
class RequestConfig:
    params: Optional[dict[str, Any]] = None
    body: Optional[Any] = None
    headers: Optional[dict[str, Any]] = None
    cookies: Optional[dict[str, Any]] = None


class RestClient:
    def __init__(self, base_url: str = '', timeout: httpx.Timeout = None) -> None:
        self.client = httpx.AsyncClient()
        self.client.base_url = base_url
        self.client.timeout = timeout

    @classmethod
    def init(cls, base_url='', timeout=httpx.Timeout(240.0, connect=10.0)):
        return cls(base_url, timeout)

    async def post(self, end_point: str, config: RequestConfig = None, raise_for_status: bool = False):
        try:
            response = await self.client.post(end_point, params=config.params, json=jsonable_encoder(config.body), headers=config.headers, cookies=config.cookies)
            if raise_for_status:
                response.raise_for_status()
            response = response.json()
            return response
        except httpx.ConnectError as error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f'{error.request.url.port} service unavailable') from error
        except Exception as error:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error)) from error

    async def get(self, end_point: str, config: RequestConfig = None, raise_for_status: bool = False):
        try:
            response = await self.client.get(end_point, params=config.params, headers=config.headers, cookies=config.cookies)
            if raise_for_status:
                response.raise_for_status()
            response = response.json()
            return response
        except httpx.ConnectError as error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f'{error.request.url.port} service unavailable') from error
        except Exception as error:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error)) from error

    async def patch(self, end_point: str, config: RequestConfig = None, raise_for_status: bool = False):
        try:
            response = await self.client.patch(end_point, params=config.params, json=jsonable_encoder(config.body), headers=config.headers, cookies=config.cookies)
            if raise_for_status:
                response.raise_for_status()
            response = response.json()
            return response
        except httpx.ConnectError as error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f'{error.request.url.port} service unavailable') from error
        except Exception as error:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error)) from error

    async def put(self, end_point: str, config: RequestConfig = None, raise_for_status: bool = False):
        try:
            response = await self.client.put(end_point, params=config.params, json=jsonable_encoder(config.body), headers=config.headers, cookies=config.cookies)
            if raise_for_status:
                response.raise_for_status()
            response = response.json()
            return response
        except httpx.ConnectError as error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f'{error.request.url.port} service unavailable') from error
        except Exception as error:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error)) from error

    async def delete(self, end_point: str, config: RequestConfig = None, raise_for_status: bool = False):
        try:
            response = await self.client.request('DELETE', end_point, params=config.params, json=jsonable_encoder(config.body), headers=config.headers, cookies=config.cookies)
            if raise_for_status:
                response.raise_for_status()
            response = response.json()
            return response
        except httpx.ConnectError as error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f'{error.request.url.port} service unavailable') from error
        except Exception as error:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error)) from error
