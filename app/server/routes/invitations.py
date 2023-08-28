from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.invitations import InvitationCreateRequest
from app.server.services import invitations
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/invite', summary='Invites users/teams')
async def invite(params: InvitationCreateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    data = await invitations.invite(params, _token)
    return {'data': data, 'status': 'SUCCESS'}
