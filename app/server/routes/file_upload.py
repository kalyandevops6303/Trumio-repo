from typing import Any

from fastapi import APIRouter, Depends

from app.server.services import file_upload
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/user/profile/image-url', summary='Get profile image upload url')
async def get_profile_upload_url(filename: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    data = await file_upload.get_profile_upload_url(filename, _token)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/team-logo-url', summary='Get team logo image upload url')
async def get_team_logo_upload_url(filename: str, _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    data = await file_upload.get_team_logo_upload_url(filename, _token)

    return {'data': data, 'status': 'SUCCESS'}
