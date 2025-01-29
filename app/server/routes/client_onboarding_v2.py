from typing import Any

from fastapi import APIRouter, Depends

from app.response_schemas import client_onboarding_v2 as response_schema
from app.server.models.client_info import ClientInfoCreateRequest, ClientInfoUpdateRequestV2
from app.server.services import client_onboarding_v2
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/client/account-details', summary='Creates a new account for a Client type user for flexternship', responses=response_schema.CREATE_CLIENT_ACCOUNT_RESPONSE_SCHEMA)
async def create_client_account(params: ClientInfoCreateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Creates a new account for a Client user for flexternship.

    Args:
        params (ClientInfoCreateRequest): The request parameters for creating the account.
        _token: The authentication token.

    Returns:
        dict[str, Any]: The response data and status.
    """
    data = await client_onboarding_v2.create_client_account(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/client/profile-details', summary='Updates a client\'s profile details', responses=response_schema.UPDATE_PROFILE_DETAILS_RESPONSE_SCHEMA, deprecated=True)
async def update_client_profile_details(params: ClientInfoUpdateRequestV2, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Update a client's profile details.

    Args:
        params: Request parameters containing the updated client information.
        _token: JWT token for authentication.

    Returns:
        A dictionary containing the updated client information and a status message.
    """
    data = await client_onboarding_v2.update_client_profile_details(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/client/organisation-details', summary='Gets the organisation details for the client', responses=response_schema.GET_CLIENT_ORGANISATION_RESPONSE_SCHEMA)
async def get_organisation_details(_token=Depends(JWTAuthUser([enums.Role.CLIENT]))):
    """
    Gets the organisation details for the client
    Args:
        _token: JWT auth token

    Returns:
        A dictionary containing details of the client's organisation

    """
    data = await client_onboarding_v2.get_organisation_details(_token)
    return {'data': data, 'status': 'SUCCESS'}
