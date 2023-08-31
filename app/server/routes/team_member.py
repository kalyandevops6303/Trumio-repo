from typing import Any, Optional

from fastapi import APIRouter, Body, Depends, Query

from app.server.models import team_info as team_models
from app.server.services import team_member
from app.server.static.enums import Role, TeamJoinRequestStatus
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
async def visited_invite_link(update_request: team_models.TeamMemberValidateLink):
    # await team_member.update_invite(update_request)
    await team_member.validate_deep_link(update_request.token)
    return {'status': 'SUCCESS'}


@router.delete('/team/delete-member', summary='Update a member')
async def delete_member(update_team_member: team_models.TeamMemberDB, _token=Depends(JWTAuthUser([Role.TALENT]))):
    await team_member.delete_member(update_team_member, _token)
    return {'status': 'SUCCESS'}


@router.get('/team/members', summary='Gets all the members for a team.')
async def get_team_members_handler(project_id: str, team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([Role.TALENT]))):
    # pylint: disable=too-many-arguments
    data = await team_member.get_team_members(project_id, team_id, search_text, page, page_size, token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/best-talents', summary='Get best talents for a team')
async def get_best_talents(team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT]))):
    data = await team_member.get_best_talents(team_id, search_text, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/favourite-talents', summary='Get favourite talents of a team')
async def get_favourite_talents(team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT]))):
    data = await team_member.get_favourite_talents(team_id, search_text, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/alma-mater-talents', summary='Get alma-mater talents of a team')
async def get_alma_mater_talents(team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT]))):
    data = await team_member.get_alma_mater_talents(team_id, search_text, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/team/send-invitations', summary='Send invitations')
async def send_invitations(
    team_id: str = Query(),
    talent_ids: list[str] = Body(default=[], description='Required for notifications.'),
    redirect_url: str = Body(default=''),
    message: Optional[str] = Body(default=''),
    _token=Depends(JWTAuthUser([Role.TALENT])),
):
    await team_member.send_invitations(team_id, talent_ids, redirect_url, message, _token)
    return {'status': 'SUCCESS'}


@router.get('/team/get-invitation/{invitation_id}', summary='Get team invitation details')
async def get_invitation(invitation_id: str, _token=Depends(JWTAuthUser([Role.TALENT]))):
    data = await team_member.get_invitation(invitation_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/teams/join-request', summary='Create team join request')
async def create_team_join_request(params: team_models.JoinRequest, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:

    data = await team_member.create_team_join_request(params, _token)

    return {'data': data, 'status': 'SUCCESS'}


@router.put('/teams/join-request', summary='Update team join request status')
async def update_team_join_request_status(request_id: str = Body(), request_status: TeamJoinRequestStatus = Body(), _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:

    data = await team_member.change_team_join_request_status(request_id, request_status, _token)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/teams/join-request', summary='Get team join request')
async def get_team_join_requests(team_id: str, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    user_id = _token['user_id']
    data = await team_member.list_team_join_requests(user_id, team_id, page, page_size)

    return {'data': data, 'status': 'SUCCESS'}
