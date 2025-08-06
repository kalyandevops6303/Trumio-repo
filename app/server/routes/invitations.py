from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile

from app.response_schemas import invitation
from app.server.models.invitations import CreateRequest, DelegateInvitationRequest, FlexternInvitationRequest, ProjectFlexternInvitationRequest, ProjectTeamAllocationRequest
from app.server.services import invitations
from app.server.static import enums
from app.server.utils.rate_limiting_util import RateLimiting
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/request/send', summary='Sends requests to users.', deprecated=True)
async def send_request_handler(params: CreateRequest, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:

    data = await invitations.send_request(params, team_id, token)

    return {'data': data, 'status': 'SUCCESS'}


@router.put('/invitation/accept/{invitation_id}', summary='Accepts an invitation.', deprecated=True)
async def accept_invitation(invitation_id: str, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:

    data = await invitations.accept_invitation(invitation_id, team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.delete('/invitation/reject/{invitation_id}', summary='Rejects an invitation.', deprecated=True)
async def reject_invitation(invitation_id: str, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:

    data = await invitations.reject_invitation(invitation_id, team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/invitation/{invitation_id}', summary='Get an invitation by ID.', deprecated=True)
async def get_invitation_by_id(invitation_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    data = await invitations.get_invitation_by_id(invitation_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/invitations/sent', summary='Gets all sent invitations.', deprecated=True)
async def get_invitations(
    project_id: Optional[str] = Query(None), team_id: Optional[str] = Query(None), page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))
) -> dict[str, Any]:
    project_id = str(project_id) if project_id else ''
    team_id = str(team_id) if team_id else ''
    data = await invitations.get_invitations(project_id, team_id, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/invitation/delegate', summary='Send an invitation to a delegate.', responses=invitation.json_response_schemas['invitation_delegate_response_schema.json'], deprecated=True)
async def send_delegate_invitation(invitation_request: DelegateInvitationRequest, request: Request, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))):
    rate_limiting = RateLimiting(user_id=_token['user_id'], request=request)
    await rate_limiting.verify_rate_limit()
    data = await invitations.send_delegate_invitation(invitation_request, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/invitation/flextern', summary='Send an invitation to a flextern.', responses=invitation.json_response_schemas['invitation_flextern_response_schema.json'], deprecated=True)
async def send_flextern_invitation(invitation_request: FlexternInvitationRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.SUPER_ADMIN]))):
    data = await invitations.send_flextern_invitation(invitation_request, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/invitation/project/flextern', summary='Send flextern invitations from CSV file', responses=invitation.json_response_schemas['invitation_project_flextern_response_schema.json'])
async def send_project_flextern_invitations(invitation_request: ProjectFlexternInvitationRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))):
    data = await invitations.send_project_flextern_invitations(invitation_request, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get(
    '/invitation/delegate/status',
    summary='Lists all delegate invitations sent by the client',
    responses=invitation.json_response_schemas['invitation_delegate_status_response_schema.json'],
    deprecated=True,
)
async def get_delegate_invitations(page: int = 1, page_size: int = 20, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    List all delegate invitations sent by the client.

    Args:
        _token: JWT token for authentication.

    Returns:
        A dictionary containing the data of delegate invitations and their status
    """

    data = await invitations.get_delegate_invitations(_token, page=page, page_size=page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/invitation/delegate/bulk', summary='Send delegate invitations from CSV file', deprecated=True)
async def send_bulk_delegate_invitations(file: UploadFile = File(...), _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await invitations.send_bulk_delegate_invitations(file, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/invitation/token/{email}', summary='Get invitation token by email')
async def get_invitation_token(email: str, _token=Depends(JWTAuthUser([enums.Role.SUPER_ADMIN]))):
    token = await invitations.get_invitation_token(email, _token)
    return {'data': token, 'status': 'SUCCESS'}


@router.post('/invitation/flextern/project_team_allocation', summary='Update project team allocation')
async def update_project_team_allocation(project_team_allocation_request: ProjectTeamAllocationRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT]))):
    data = await invitations.update_project_team_allocation(project_team_allocation_request, _token)
    return {'data': data, 'status': 'SUCCESS'}
