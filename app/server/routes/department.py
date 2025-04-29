from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.department import DepartmentCreateRequest
from app.server.services import department
from app.server.static import enums
from app.server.utils.schema_util import ObjectId
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/department/create', summary='Creates a new department')
async def create_department(params: DepartmentCreateRequest, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Creates a new department.

    Args:
    - params: The request parameters for creating the department.
    - token: The authentication token for the user.

    Returns:
    - A dictionary containing the status and data of the created department.
    """
    data = await department.create_department(params, _token)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/department/list', summary='Lists all departments')
async def list_departments(org_slug_id: ObjectId, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Lists all departments for a given organization.

    Args:
    - org_slug_id: The slug ID of the organization.
    - _token: The authentication token for the user.

    Returns:
    - A dictionary containing the status and data of the list of departments.
    """
    data = await department.list_departments(org_slug_id)
    return {'status': 'SUCCESS', 'data': data}
