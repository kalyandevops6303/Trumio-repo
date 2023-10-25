from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.project_area import ProjectAreaCreateRequest, ProjectAreaUpdateRequest
from app.server.services import project_area
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/project-area/create', summary='Creates a new project-area')
async def create_project_area(params: ProjectAreaCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new project-area.

    Args:
    - `params` (ProjectAreaCreateRequest): The request parameters for creating a project-area.
    - `_token` (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token for the user making the request.

    Returns:
    - `dict[str, Any]`: A dictionary containing the status and data of the created project-area.
    """
    data = await project_area.create_area(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/project-area/batch-create', summary='Crateas a batch of project-area')
async def create_lanuage_batch(params: list[ProjectAreaCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Create a batch of project areas.

    Args:
        params (list[ProjectAreaCreateRequest]): A list of project area create request objects.
        _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The JWT authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the batch creation process.
    """
    data = await project_area.create_area_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/project-area/all', summary='Gets all project-area')
async def get_all_language() -> dict[str, Any]:
    """
    Gets all project-areas.

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the operation.
    """
    data = await project_area.get_all_area()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/project-area/paginated', summary='Gets all project-area in paginated form')
async def get_all_area_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all project areas in paginated form.

    Args:
        page (int): The current page number. Default is 1.
        page_size (int): The number of items per page. Default is 10.
        search_query (Optional[str]): The search query to filter the results. Default is None.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved data and the status.
    """
    data = await project_area.get_all_area_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/project-area/update/{area_id}', summary='Updates a project-area')
async def update_language(area_id: str, params: ProjectAreaUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Updates a project-area.

    Args:
        area_id (str): The ID of the project-area to be updated.
        params (ProjectAreaUpdateRequest): The updated parameters for the project-area.
        _token (Depends(JWTAuthUser)): The token for authentication. Only users with the roles Talent, Client, and Super Admin are allowed.

    Returns:
        dict[str, Any]: A dictionary containing the updated data and the status of the operation.
    """
    data = await project_area.update_area(area_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/project-area/delete/{area_id}', summary='Deletes a project-area')
async def delete_language(area_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Deletes a project-area.

    Args:
        area_id (str): The ID of the area to be deleted.
        _token: The JWT authentication token. Defaults to the token obtained from JWTAuthUser with roles [Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN].

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the deletion operation.
    """
    data = await project_area.delete_area(area_id)
    return {'status': 'SUCCESS', 'data': data}
