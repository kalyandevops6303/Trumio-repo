from typing import Any, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

import app.server.database.core_data as core_service
from app.response_schemas import user
from app.server.models.users import UserReportRequest
from app.server.services import client_onboarding_v2, comet_chat, talent_onboarding
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/user/details', summary='Get user details', responses=user.json_response_schemas['user_details_response_schema.json'])
async def get_user_details(org_slug_id: Optional[str] = None, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get user details.

    This function retrieves the details of a user. It requires the user's token for authentication.

    Args:
    - `_token` (Depends): The user's token for authentication. Defaults to `JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT])`.

    Returns:
    - dict[str, Any]: A dictionary containing the user's details and the status of the operation.
    """
    user_id = _token['user_id']
    user_type = _token['user_type']
    if user_type == enums.Role.CLIENT:
        client_invitation = await core_service.read_one(
            Collections.FLEXTERN_INVITATION,
            data_filter={'invitee.user_id': user_id, 'invitation_type': {'$in': [enums.FlexternInvitationType.FLEXTERN_CLIENT, enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE]}},
        )
        org_slug_id = client_invitation.get('org_slug_id')
        if not org_slug_id:
            client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': _token['user_id']})
            org_slug_id = client_info.get('org_slug_id')
    data = await talent_onboarding.get_user_details(user_id, user_type, _token, org_slug_id)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/user/comet-chat-details', summary='Get comet chat user details', deprecated=True)
async def get_user_comet_chat_details(user_id: str) -> dict[str, Any]:
    """
    Retrieves the comet chat user details for the given user ID.

    Args:
        user_id (str): The ID of the user.

    Returns:
        dict[str, Any]: A dictionary containing the user details and the status.
    """
    # Retrieve user details from comet chat API
    data = await comet_chat.get_user(user_id)

    # Return the user details and status
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/user/profile-percentage', summary='Get user profile percentage', deprecated=True)
async def get_user_profile_percentage(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get user profile percentage.

    Args:
        _token (Depends): The JWT token containing user information. Defaults to JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]).

    Returns:
        dict[str, Any]: A dictionary containing the user profile percentage data and status.
    """
    user_id = _token['user_id']
    user_type = _token['user_type']

    data = await talent_onboarding.get_user_profile_percentage(user_id, user_type)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/flextern/profile-percentage', summary='Get flextern profile percentage', responses=user.json_response_schemas['flextern_profile_percentage_response_schema.json'])
async def get_flextern_profile_percentage(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get flextern profile percentage.

    Args:
        _token (Depends): The JWT token containing user information. Defaults to JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]).

    Returns:
        dict[str, Any]: A dictionary containing the user profile percentage data and status.
    """
    user_id = _token['user_id']
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not existing_user['is_flextern']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.FLEXTERN_NOT_FOUND)
    if existing_user['user_type'] == enums.Role.TALENT:
        data = await talent_onboarding.get_flextern_profile_percentage(user_id)
    else:
        data = await client_onboarding_v2.get_flextern_profile_percentage(user_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/user/checkpoint/complete', summary='Set user checkpoint to complete', responses=user.json_response_schemas['user_checkpoint_complete_response_schema.json'])
async def set_checkpoint_to_complete(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Set user checkpoint to complete.

    Args:
        _token: The JWT token for authentication. (default = Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT])))

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the operation.
    """
    data = await talent_onboarding.set_checkpoint_to_complete(_token)

    return {'data': data, 'status': 'SUCCESS'}


@router.post('/user/report', summary='Report a user', deprecated=True)
async def report_user(params: UserReportRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Report a user.

    Args:
        params (UserReportRequest): The user ID and reason for reporting.
        _token: The JWT token for authentication. (default = Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT])))

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the operation.
    """
    data = await talent_onboarding.report_user(_token, params)

    return {'data': data, 'status': 'SUCCESS'}


@router.post('/webhook-meeting-transcript', deprecated=True)
async def webhook_meeting_transcript(request: Request, x_read_signature: Optional[str] = Header(None, alias='X-Read-Signature')) -> dict[str, Any]:
    """
    Handle incoming webhook events related to payments.

    Args:
        request (Request): The incoming request object.

    Returns:
        dict: A dictionary containing a message indicating that the webhook has been received
            and will be processed in the background.
    """
    # Get the raw body data from the request
    webhook_data = await request.body()
    print(webhook_data)
    print(x_read_signature)
    return {'message': 'Webhook even captured'}
