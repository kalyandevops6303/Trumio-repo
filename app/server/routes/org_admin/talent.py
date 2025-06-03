from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.server.services.org_admin.talent import OrgAdminTalentService
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


# pylint: disable=too-many-arguments, too-many-positional-arguments, too-many-locals
@router.get('/talents/paginated', summary='Get all the talents in the organization')
async def get_all_talents_paginated(
    _token=Depends(JWTAuthUser([enums.Role.CLIENT])),
    search_query: Optional[str] = None,
    page: int = 1,
    page_size: int = 10,
    department_filter: Optional[list[str]] = Query(None),
    cohort_filter: Optional[list[str]] = Query(None),
    status_filter: Optional[list[str]] = Query(None),
) -> dict[str, Any]:
    """
    Get all the talents in the organization
    """
    user_id = _token['user_id']
    data = await OrgAdminTalentService(user_id).get_all_talents_paginated(
        search_query=search_query, page=page, page_size=page_size, department_filter=department_filter, cohort_filter=cohort_filter, status_filter=status_filter
    )
    return {'status': 'SUCCESS', 'data': data}


@router.get('/users/history', summary='Get the history of the users in the organization')
async def get_user_history(user_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get the history of the users in the organization
    """
    data = await OrgAdminTalentService.get_user_history(user_id=user_id)
    return {'status': 'SUCCESS', 'data': data}
