from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.client_info import ClientInfoCreateRequest, ClientInfoUpdateRequest
from app.server.services import client_onboarding
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/client/account-details', summary='Creates a new account for a Client type user')
async def create_talent_account(params: ClientInfoCreateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await client_onboarding.create_client_account(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/client/profile-details', summary='Updates a client\'s profile details')
async def update_talent_profile_details(params: ClientInfoUpdateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await client_onboarding.update_client_profile_details(params, _token)
    return {'data': data, 'status': 'SUCCESS'}
