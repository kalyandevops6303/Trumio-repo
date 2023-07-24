from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models import team_info as team_models
from app.server.services import team_member
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/team/invite_member', summary='Invite a member')
async def add_team_member(invite_request: team_models.TeamMemberInviteRequest, _token=Depends(JWTAuthUser([Role.TALENT]))):
    data = await team_member.invite_team_member(invite_request, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/team/update_member', summary='Update a member')
async def update_member(update_team_member: team_models.TeamMemberUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT]))):
    await team_member.update_member(update_team_member, _token)


@router.get('/team/all_members', summary='Gets all team members (Paginated)')
async def get_all_team_members(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await team_member.get_all_teams_members_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}
