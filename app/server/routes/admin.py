from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.users import SuperAdminCreateRequest
from app.server.services import admin
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/super-admin/create', summary='Creates a new super admin user')
async def create_super_admin(params: SuperAdminCreateRequest, _token=Depends(JWTAuthUser([enums.Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await admin.create_super_admin(params)
    return {'status': 'SUCCESS', 'data': data}


@router.delete('/super-admin/delete/{user_id}', summary='Deletes a super admin user')
async def delete_super_admin(user_id: str, _token=Depends(JWTAuthUser([enums.Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await admin.delete_super_admin(user_id)
    return {'status': 'SUCCESS', 'data': data}
