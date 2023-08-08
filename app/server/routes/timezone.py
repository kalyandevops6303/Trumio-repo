from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.timezone import TimezoneCreateRequest, TimezoneUpdateRequest
from app.server.services import timezone
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/timezone/create', summary='Creates a new timezone')
async def create_timezone(params: TimezoneCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await timezone.create_timezone(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/timezone/batch-create', summary='Crateas a batch of timezones')
async def create_lanuage_batch(params: list[TimezoneCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await timezone.create_timezone_batch(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/timezone/all', summary='Gets all timezones')
async def get_all_timezone() -> dict[str, Any]:
    data = await timezone.get_all_timezone()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/timezone/paginated', summary='Gets all timezones in paginated form')
async def get_all_timezone_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await timezone.get_all_timezone_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/timezone/update/{timezone_id}', summary='Updates a timezone')
async def update_timezone(timezone_id: str, params: TimezoneUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await timezone.update_timezone(timezone_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/timezone/delete/{timezone_id}', summary='Deletes a timezone')
async def delete_timezone(timezone_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await timezone.delete_timezone(timezone_id)
    return {'data': data, 'status': 'SUCCESS'}
