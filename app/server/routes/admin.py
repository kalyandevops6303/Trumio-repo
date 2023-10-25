from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.users import SuperAdminCreateRequest
from app.server.services import admin
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/super-admin/create', summary='Creates a new super admin user')
async def create_super_admin(params: SuperAdminCreateRequest, _token=Depends(JWTAuthUser([enums.Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new super admin user.

    Args:
        params (SuperAdminCreateRequest): The request parameters for creating a super admin user.
        _token (Depends): The JWT authentication token for the user with the role of super admin.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the operation.
    """
    data = await admin.create_super_admin(params)
    return {'status': 'SUCCESS', 'data': data}


@router.delete('/super-admin/delete/{user_id}', summary='Deletes a super admin user')
async def delete_super_admin(user_id: str, _token=Depends(JWTAuthUser([enums.Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Deletes a super admin user.

    Args:
        user_id (str): The ID of the user to delete.
        _token (Depends(JWTAuthUser([enums.Role.SUPER_ADMIN]))): The JWT token for authentication.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the deletion process.
    """
    data = await admin.delete_super_admin(user_id)
    return {'status': 'SUCCESS', 'data': data}
