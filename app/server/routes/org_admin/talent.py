from typing import Any

from fastapi import APIRouter, Depends

from app.server.services.org_admin.talent import OrgAdminTalentService
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/users/history', summary='Get the history of the users in the organization')
async def get_user_history(user_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get the history of the users in the organization
    """
    data = await OrgAdminTalentService.get_user_history(user_id=user_id)
    return {'status': 'SUCCESS', 'data': data}
