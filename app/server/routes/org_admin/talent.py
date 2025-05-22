from typing import Any

from fastapi import APIRouter, Depends

from app.server.services.org_admin.talent import OrgAdminTalentService
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/talents/paginated', summary='Get all the talents in the organization')
async def get_all_talents_paginated(_token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get all the talents in the organization
    """
    user_id = _token['user_id']
    data = await OrgAdminTalentService(user_id).get_all_talents_paginated()
    return {'status': 'SUCCESS', 'data': data}
