from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.team_info import TeamInfoCreateRequest, TeamInfoUpdateRequest
from app.server.services import team
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/team/create', summary='Creates a new team')
async def create_team(params: TeamInfoCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    data = await team.create_team(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/team/update', summary='Updates a team')
async def update_team(params: TeamInfoUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    data = await team.update_team(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


# add auth
@router.get('/team', summary='Gets a team by ID')
async def get_team(team_id: str, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    data = await team.get_team(team_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/all', summary='Gets all teams (Paginated)')
async def get_all_teams(page: int = 1, page_size: int = 10, search_query: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    # TODO - what is the roles for auth?
    data = await team.get_all_teams_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/by-talent', summary='Gets all teams (Paginated)')
async def get_teams_by_talent(talent_id: str, page: int = 1, page_size: int = 10, search_query: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    # TODO - what is the roles for auth?
    data = await team.get_teams_by_talent(talent_id=talent_id, page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/team/delete', summary='Deletes a team')
async def delete_team(team_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    await team.delete_team(team_id)
    return {'status': 'SUCCESS'}
