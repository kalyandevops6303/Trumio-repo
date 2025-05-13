from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.org_admin.department import DepartmentCreateAndInvitationRequest
from app.server.services.org_admin import departments
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/departments/paginated', summary='Gets all departments in paginated form')
async def get_all_departments_paginated(page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await departments.get_all_departments_paginated(page=page, page_size=page_size, _token=_token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/department/create-and-invite', summary='Create a Department')
async def create_department_and_invitation(params: DepartmentCreateAndInvitationRequest, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Create Department.

    ### Args:
    - **params**: DepartmentCreateAndInvitationRequest
    - **token**: JWTAuthUser

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status and data.
    """
    data = await departments.create_department_and_invitation(params, token)
    return {'status': 'SUCCESS', 'data': data}
