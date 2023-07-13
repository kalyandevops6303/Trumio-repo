from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.talent_info import TalentInfoCreateRequest, TalentInfoUpdateRequest
from app.server.services import talent_onboarding
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/talent/account-details', summary='Creates a new account for a Talent type user')
async def create_talent_account(params: TalentInfoCreateRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    data = await talent_onboarding.create_talent_account(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/talent/profile-details', summary='Updates a user profile details')
async def update_talent_profile_details(params: TalentInfoUpdateRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    data = await talent_onboarding.update_talent_profile_details(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/user/details', summary='Get user details')
async def get_user_details(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    user_id = _token['user_id']
    user_type = _token['user_type']

    data = await talent_onboarding.get_user_details(user_id, user_type)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/user/profile-percentage', summary='Get user profile percentage')
async def get_user_profile_percentage(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    user_id = _token['user_id']
    user_type = _token['user_type']

    data = await talent_onboarding.get_user_profile_percentage(user_id, user_type)

    return {'data': data, 'status': 'SUCCESS'}


@router.post('/user/checkpoint/complete', summary='Set user checkpoint to complete')
async def set_checkpoint_to_complete(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    user_id = _token['user_id']
    data = await talent_onboarding.set_checkpoint_to_complete(user_id)

    return {'data': data, 'status': 'SUCCESS'}
