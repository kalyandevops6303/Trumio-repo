from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.project_area import ProjectAreaCreateRequest, ProjectAreaUpdateRequest
from app.server.services import project_area
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/project-area/create', summary='Creates a new project-area')
async def create_project_area(params: ProjectAreaCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await project_area.create_area(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/project-area/batch-create', summary='Crateas a batch of project-area')
async def create_lanuage_batch(params: list[ProjectAreaCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await project_area.create_area_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/project-area/all', summary='Gets all project-area')
async def get_all_language() -> dict[str, Any]:
    data = await project_area.get_all_area()
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/project-area/update', summary='Updates a project-area')
async def update_language(params: ProjectAreaUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await project_area.update_area(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/project-area/delete/{area_id}', summary='Deletes a project-area')
async def delete_language(area_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await project_area.delete_area(area_id)
    return {'status': 'SUCCESS', 'data': data}
