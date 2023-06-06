from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.expertise import SkillsCreateRequest, SkillsUpdateRequest, ToolsCreateRequest, ToolsUpdateRequest
from app.server.services import expertise
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/skills/create', summary='Creates a new skill')
async def create_education_skill(params: SkillsCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.create_skill(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/skills/batch-create', summary='Crateas a batch of skills')
async def create_skills_batch(params: list[SkillsCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.create_skill_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/skills/all', summary='Gets all skills')
async def get_all_institute() -> dict[str, Any]:
    data = await expertise.get_all_skills()
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/skills/update', summary='Updates a skill')
async def update_education_institute(params: SkillsUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.update_skill(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/skills/delete/{skill_id}', summary='Deletes a skill')
async def delete_education_institute(skill_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.delete_skill(skill_id)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/tools/create', summary='Creates a new tools')
async def create_tools(params: ToolsCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.create_tool(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/tools/batch-create', summary='Crateas a batch of tools')
async def create_tools_batch(params: list[ToolsCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.create_tool_batch(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/tools/all', summary='Gets all tools')
async def get_all_tools() -> dict[str, Any]:
    data = await expertise.get_all_tools()
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/tools/update', summary='Updates a tool')
async def update_tools(params: ToolsUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.update_tool(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/tools/delete/{tools_id}', summary='Deletes a tool')
async def delete_tools(tools_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await expertise.delete_tool(tools_id)
    return {'status': 'SUCCESS', 'data': data}
