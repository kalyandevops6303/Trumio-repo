from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.organisation_user import OrganisationUserFilter
from app.server.services import organisation_user
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.put('/organisation/user/{user_id}/status/toggle')
async def toggle_user_status(user_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))):
    data = await organisation_user.toggle_user_status(user_id, _token)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/organisation/users')
async def get_users_in_organisation(user_filter: OrganisationUserFilter, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get all users in an organisation.
    """
    data = await organisation_user.get_users_in_organisation(user_filter, _token, page, page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/organisation/users/{user_id}')
async def get_user_details(user_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get user details.
    """
    data = await organisation_user.get_user_details(user_id, _token)
    return {'data': data, 'status': 'SUCCESS'}
