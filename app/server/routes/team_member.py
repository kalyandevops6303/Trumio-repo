from typing import Optional

from fastapi import APIRouter, Depends

from app.server.models import team_info as team_models
from app.server.services import team_member
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/team/invite-member', summary='Invite a member')
async def add_team_member(invite_data: team_models.TeamInvites, _token=Depends(JWTAuthUser([Role.TALENT])), team_profile_id: str = None):
    for invite in invite_data.invite_data:
        await team_member.invite_team_member(invite, _token, invite_data.redirect_url, team_profile_id)
    return {'status': 'SUCCESS'}


@router.post('/team/invite-member/update-invite', summary='Update Invite')
async def update_invite(update_request: team_models.TeamMemberUpdateInvite, _token: Optional[str] = Depends(JWTAuthUser([Role.TALENT]))):
    await team_member.update_invite(update_request, _token)
    return {'status': 'SUCCESS'}


@router.post('/team/invite-member/validate-deep-link', summary='Validate deep link')
async def visited_invite_link(update_request: team_models.TeamMemberUpdateInvite):
    await team_member.update_invite(update_request)
    return {'status': 'SUCCESS'}


@router.delete('/team/delete-member', summary='Update a member')
async def delete_member(update_team_member: team_models.TeamMemberDB, _token=Depends(JWTAuthUser([Role.TALENT]))):
    await team_member.delete_member(update_team_member, _token)
    return {'status': 'SUCCESS'}


# @router.get("/team/all_members", summary="Gets all team members (Paginated)")
# async def get_all_team_members(
#     page: int = 1, page_size: int = 10, search_query: Optional[str] = None
# ) -> dict[str, Any]:
#     data = await team_member.get_all_teams_members_paginated(
#         page=page, page_size=page_size, search_query=search_query
#     )
#     return {"data": data, "status": "SUCCESS"}
