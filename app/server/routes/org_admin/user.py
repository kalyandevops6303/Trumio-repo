from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

import app.server.routes.route_dependencies as dependencies
from app.response_schemas.org_admin_response_schemas.user import TOGGLE_USER_ORG_UNIT_STATUS_RESPONSE
from app.server.models.org_admin.user import OrganisationUserFilter, OrganisationUserToggleStatusRequest, OrganisationUserUpdateRequest
from app.server.services.org_admin.user import OrganisationUserService
from app.server.static import enums
from app.server.utils.rate_limiting_util import rate_limiter

router = APIRouter()


@router.put('/organisation/user/{user_id}/status/toggle', responses=TOGGLE_USER_ORG_UNIT_STATUS_RESPONSE)
async def toggle_user_org_unit_status(user_id: str, toggle_status_request: OrganisationUserToggleStatusRequest, existing_client=Depends(dependencies.check_client)):
    """
    Toggle user org unit status.
    Accepts Client token.

    ### Args:
    - **user_id**: The id of the user to toggle the status of.
    - **toggle_status_request**: The request to toggle the status of the user.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status of the toggle.
    """
    # Each user can't be toggled more than 5 times in a day to prevent creating too many history records
    cache_key = f'toggle_user_org_unit_status_{user_id}_{toggle_status_request.org_unit_type}_{toggle_status_request.org_unit_id}'
    try:
        await rate_limiter(cache_key, 5, time_delta=timedelta(days=1))
    except HTTPException as e:
        raise HTTPException(status_code=e.status_code, detail='User can\'t be toggled more than 5 times in a day') from e
    data = await OrganisationUserService(existing_client, enums.Role.CLIENT).toggle_user_org_unit_status(user_id, toggle_status_request)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/organisation/users')
async def get_users_in_organisation(user_filter: OrganisationUserFilter, page: int = 1, page_size: int = 10, existing_client=Depends(dependencies.check_client)) -> dict[str, Any]:
    """
    Get all users in an organisation.

    ### Args:
    - **user_filter**: The filter to get the users in the organisation.
    - **page**: The page number.
    - **page_size**: The size of the page.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the list of users.
    """
    data = await OrganisationUserService(existing_client, enums.Role.CLIENT).get_users_in_organisation(user_filter, page, page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/organisation/user/{user_id}')
async def get_user_details(user_id: str, existing_client=Depends(dependencies.check_client)) -> dict[str, Any]:
    """
    Get user details.
    Accepts Client token.

    ### Args:
    - **user_id**: The id of the user to get the details of.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the details of the user.
    """
    data = await OrganisationUserService(existing_client, enums.Role.CLIENT).get_user_details(user_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/organisation/user/{user_id}')
async def update_user_details(user_id: str, user_details: OrganisationUserUpdateRequest, existing_client=Depends(dependencies.check_client)) -> dict[str, Any]:
    """
    Update user details.

    """
    data = await OrganisationUserService(existing_client, enums.Role.CLIENT).update_user_details(user_id, user_details)
    return {'data': data, 'status': 'SUCCESS'}
