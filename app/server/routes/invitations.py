from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.server.models.invitations import InvitationCreateRequest
from app.server.services import invitations
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/invitation/send', summary='Invites users/teams')
async def invite(params: InvitationCreateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    data = await invitations.invite(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/invitation/accept/{invitation_id}', summary='Accepts an invitation')
async def accept_invitation(invitation_id: str, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:

    data = await invitations.accept_invitation(invitation_id, team_id, token)

    return {'status': 'SUCCESS', 'data': data}


# @audit remove _ from _invitation_id and replace with invitation_id


@router.put('/invitation/reject/{invitation_id}', summary='Rejects an invitation [TODO]')
async def reject_invitation(_invitation_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    # data = await invitations.reject_invitation(params, _token)
    return {'status': 'SUCCESS'}


@router.get('/invitation/{invitation_id}', summary='Get an invitation by id')
async def get_invitation_by_id(invitation_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    data = await invitations.get_invitation_by_id(invitation_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/invitations/sent', summary='Gets all sent invitations')
async def get_invitations(
    project_id: Optional[str] = Query(None), team_id: Optional[str] = Query(None), page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))
) -> dict[str, Any]:
    project_id = str(project_id) if project_id else ''
    team_id = str(team_id) if team_id else ''
    data = await invitations.get_invitations(project_id, team_id, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}
