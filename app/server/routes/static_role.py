from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.response_schemas import roles
from app.server.models.static_role import CreateRoleRequest, UpdateRoleRequest
from app.server.services import static_role
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/talent-role', summary='Creates a new talent role', deprecated=True)
async def create_talent_role(params: CreateRoleRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new talent role.

    Args:
        params (CreateRoleRequest): The parameters for creating a role.
        _token: The authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the created role.
    """
    data = await static_role.create_talent_role(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/batch-talent-role', summary='Creates a new batch of talent roles', deprecated=True)
async def create_talent_role_batch(params: list[CreateRoleRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new batch of talent roles.

    Args:
        params (list[CreateRoleRequest]): A list of parameters for creating talent roles.
        _token: An optional token for authentication.

    Returns:
        dict[str, Any]: A dictionary containing the status of the operation and the data.
    """
    data = await static_role.create_talent_role_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/talent-role', summary='Gets all talent roles', deprecated=True)
async def get_all_talent_roles() -> list[dict[str, Any]]:
    """
    Retrieves all talent roles.

    Returns:
        list[dict[str, Any]]: A list of talent roles, each represented as a dictionary.
    """
    return await static_role.get_all_talent_roles()


@router.get('/talent-role/paginated', summary='Gets all talent roles in paginated form', responses=roles.json_response_schemas['talent-role_paginated_response_schema.json'])
async def get_all_talent_roles_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Gets all talent roles in paginated form.

    Args:
        page (int, optional): The page number of the paginated results. Defaults to 1.
        page_size (int, optional): The number of results per page. Defaults to 10.
        search_query (str, optional): The search query to filter the results. Defaults to None.

    Returns:
        dict[str, Any]: A dictionary containing the paginated talent roles and the status of the request.
    """
    data = await static_role.get_all_talent_roles_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/talent-role/{role_id}', summary='Updates a talent role', deprecated=True)
async def update_talent_role(role_id: str, params: UpdateRoleRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Updates a talent role.

    Args:
        role_id (str): The ID of the role to be updated.
        params (UpdateRoleRequest): The updated role information.
        _token (Depends): The JWT authentication token. Defaults to Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN])).

    Returns:
        dict[str, Any]: A dictionary containing the updated role data and status.
    """
    data = await static_role.update_talent_role(role_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/talent-role/{role_id}', summary='Deletes a talent role', deprecated=True)
async def delete_talent_role(role_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Deletes a talent role.

    Args:
        role_id (str): The ID of the talent role to be deleted.
        _token (Depends): An instance of the JWTAuthUser dependency.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the deletion process.
    """
    data = await static_role.delete_talent_role(role_id)
    return {'status': 'SUCCESS', 'data': data}
