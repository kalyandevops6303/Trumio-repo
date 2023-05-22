from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.talent_info import TalentInfoCreateDB, TalentInfoCreateRequest
from app.server.models.users import UserUpdateDB
from app.server.static import enums, localization
from app.server.static.collections import Collections


async def create_talent_account(params: TalentInfoCreateRequest, token=dict[str, Any]) -> dict[str, Any]:
    """
    Creates a talent account details for a user.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account creation parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the created talent information.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    talent_data = params.dict()
    talent_data['user_id'] = token['user_id']
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_ID_TOKEN_INVALID)
    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': token['user_id']})
    if talent_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_TALENT_EXISTS)
    user_update = UserUpdateDB(checkpoint=enums.Checkpoint.PROFILE_DETAILS).dict(exclude_none=True)
    talent_info = TalentInfoCreateDB(**talent_data)
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            talent_info = await core_service.create_one(Collections.TALENT_INFO, talent_info)
            user_update = await core_service.update_one(Collections.USERS, user_details['_id'], update={'$set': user_update})
    return talent_info
