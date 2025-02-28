from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.passport import PassportCreateDB
from app.server.models.users import SuperAdminCreateRequest, UserCreateDB, UserUpdateDB
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import crypto_utils


async def create_super_admin(params: SuperAdminCreateRequest):

    email_exists = await core_service.read_one(Collections.USERS, {'email': params.email})
    if email_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_EMAIL_EXISTS)

    admin_data = {
        'email': params.email,
        'country_code': params.country_code,
        'phone': params.phone,
        'user_type': enums.Role.SUPER_ADMIN,
        'email_verified': True,
        'phone_verified': True,
        'checkpoint': enums.Checkpoint.COMPLETE,
        'oauth_type': enums.OAuthType.NONE,
        'account_status': enums.AccountStatus.ACTIVE,
    }
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            user_data = UserCreateDB(**admin_data)
            user_data = await core_service.create_one(Collections.USERS, user_data.model_dump(), session=session)
            passport_data = PassportCreateDB(user_id=user_data['_id'], password=crypto_utils.hash_bcrypt(params.password), user_type=enums.Role.SUPER_ADMIN)
            passport_data = await core_service.create_one(Collections.PASSPORT, passport_data.model_dump(), session=session)

    return {'message': 'Super admin created successfully!'}


async def delete_super_admin(user_id: str) -> dict[str, Any]:
    user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not user or user['is_deleted']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_USER_NOT_FOUND)

    updated_user = UserUpdateDB(is_deleted=True).model_dump(exclude_none=True)

    await core_service.update_one(Collections.USERS, user_id, update={'$set': updated_user})

    return {'message': 'User deleted successfully!'}
