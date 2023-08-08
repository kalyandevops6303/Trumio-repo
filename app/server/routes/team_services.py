from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.team_services import ServiceCreateRequest, ServiceUpdateRequest
from app.server.services import team_services
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/team-service/create', summary='Creates a new service')
async def create_service(params: ServiceCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await team_services.create_service(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/team-service/batch-create', summary='Crateas a batch of services')
async def create_service_batch(params: list[ServiceCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await team_services.create_service_batch(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team-service/all', summary='Gets all services')
async def get_all_service() -> dict[str, Any]:
    data = await team_services.get_all_service()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team-service/paginated', summary='Gets all services in paginated form')
async def get_all_service_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await team_services.get_all_service_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/team-service/update/{service_id}', summary='Updates a service')
async def update_service(service_id: str, params: ServiceUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await team_services.update_service(service_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/team-service/delete/{service_id}', summary='Deletes a service')
async def delete_service(service_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await team_services.delete_service(service_id)
    return {'data': data, 'status': 'SUCCESS'}
