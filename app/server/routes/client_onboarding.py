from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.client_info import ClientInfoCreateRequest, ClientInfoUpdateRequest
from app.server.services import client_onboarding
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/client/account-details', summary='Creates a new account for a Client type user')
async def create_client_account(params: ClientInfoCreateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Creates a new account for a Client type user.

    Args:
        params (ClientInfoCreateRequest): The request parameters for creating the account.
        _token: The authentication token.

    Returns:
        dict[str, Any]: The response data and status.
    """
    data = await client_onboarding.create_client_account(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/client/profile-details', summary='Updates a client\'s profile details')
async def update_client_profile_details(params: ClientInfoUpdateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Update a client's profile details.

    Args:
        params: Request parameters containing the updated client information.
        _token: JWT token for authentication.

    Returns:
        A dictionary containing the updated client information and a status message.
    """
    # Call the function to update the client's profile details
    data = await client_onboarding.update_client_profile_details(params, _token)

    # Return the updated client information and a success status
    return {'data': data, 'status': 'SUCCESS'}
