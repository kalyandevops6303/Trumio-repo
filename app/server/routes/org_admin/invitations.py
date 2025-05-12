from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.org_admin.invitations import OrganisaationInvitationCheck, OrganisationUserInvitationRequest
from app.server.services.org_admin import organisation_invitations
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/invitation/organisation/check', summary='Check whether the email has invitation or not')
async def check_organisation_admin_invitation(params: OrganisaationInvitationCheck, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Check whether the email has invitation or not.

    Args:
        params: OrganisationAdminInvitationRequest
        _token: JWTAuthUser

    Returns:
        dict[str, Any]: A dictionary containing the status and data.
    """
    data = await organisation_invitations.check_organisation_admin_invitation(params, token['user_id'])

    return {'status': 'SUCCESS', 'data': data}


@router.post('/invitation/organisation/user', summary='Invite a user department admin or project advisor')
async def invite_organisation_user(params: OrganisationUserInvitationRequest, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Invite Organisation User.

    ### Args:
    - **params**: OrganisationUserInvitationRequest
    - **_token**: JWTAuthUser

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status and data.
    """

    data = await organisation_invitations.invite_organisation_user(params, token['user_id'])
    return {'status': 'SUCCESS', 'data': data}


@router.post('/invitation/organisation/user/resend', summary='Resend the invitation to the user')
async def resend_organisation_user_invitation(user_id: str, token=Depends(JWTAuthUser([enums.Role.CLIENT]))):
    """
    Resend the invitation to the user.

    ### Args:
    - **user_id**: str
    - **_token**: JWTAuthUser

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status and data.
    """

    data = await organisation_invitations.resend_organisation_user_invitation(user_id, token['user_id'])
    return {'status': 'SUCCESS', 'data': data}
