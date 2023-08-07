from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.static_role import CreateRoleRequest, UpdateRoleRequest
from app.server.services import static_role
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/talent-role', summary='Creates a new talent role')
async def create_talent_role(params: CreateRoleRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await static_role.create_talent_role(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/batch-talent-role', summary='Creates a new batch of talent roles')
async def create_talent_role_batch(params: list[CreateRoleRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await static_role.create_talent_role_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/talent-role', summary='Gets all talent roles')
async def get_all_talent_roles() -> list[dict[str, Any]]:
    return await static_role.get_all_talent_roles()


@router.get('/talent-role/paginated', summary='Gets all talent roles in paginated form')
async def get_all_talent_roles_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await static_role.get_all_talent_roles_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/talent-role/{role_id}', summary='Updates a talent role')
async def update_talent_role(role_id: str, params: UpdateRoleRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await static_role.update_talent_role(role_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/talent-role/{role_id}', summary='Deletes a talent role')
async def delete_talent_role(role_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await static_role.delete_talent_role(role_id)
    return {'status': 'SUCCESS', 'data': data}
