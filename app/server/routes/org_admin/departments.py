from typing import Any, Literal

from fastapi import APIRouter, Depends

from app.server.models.department import DepartmentCreateRequest
from app.server.services.org_admin.departments import DepartmentService
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/departments/create', summary='Creates a new department')
async def create_department(params: DepartmentCreateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Creates a new department.

    Args:
    - params: The request parameters for creating the department.
    - token: The authentication token for the user.

    Returns:
    - A dictionary containing the status and data of the created department.
    """
    user_id = _token['user_id']
    data = await DepartmentService(user_id).create_department(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/departments/paginated', summary='Gets all departments in paginated form')
async def get_all_departments_paginated(page: int = 1, page_size: int = 10, include_details: bool = True, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get all departments accessible to the user.

    Args:
        page: The page number to retrieve
        page_size: The number of items per page
        include_details: When True, includes details like department admins, talent counts and project counts

    Returns:
        A dictionary with status and departments data with pagination
    """
    user_id = _token['user_id']
    data = await DepartmentService(user_id).get_all_departments_paginated(page=page, page_size=page_size, include_details=include_details)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/departments/users', summary='Gets all users in a department')
async def get_department_users(
    department_id: str, entity_type: Literal[enums.Role.TALENT, enums.Role.CLIENT], page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))
) -> dict[str, Any]:
    data = await DepartmentService(token['user_id']).get_department_users(department_id, entity_type, page, page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/departments/toggle_status', summary='Toggles the status of a department')
async def toggle_department_status(department_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Toggles the status of a department.

    Args:
    - department_id: The ID of the department to toggle the status of.
    - token: The authentication token for the user.

    Returns:
    - A dictionary containing the status and data of the updated department.
    """
    user_id = _token['user_id']
    data = await DepartmentService(user_id).toggle_department_status(department_id)
    return {'status': 'SUCCESS', 'data': data}
