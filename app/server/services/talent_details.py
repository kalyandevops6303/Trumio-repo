from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.static import localization
from app.server.static.collections import Collections


async def get_talent_details(user_id: str) -> dict[str, Any]:
    """
    Gets the details of a talent identified by the given user ID.

    Args:
        user_id (str): The unique identifier of the user.

    Returns:
        A dictionary containing the talent details of the user.
    Raises:
        HTTPException: If the user or talent details are not found, returns a 404 status code
        and the appropriate exception detail message.
    """
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    talent_details = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id})
    if not talent_details or talent_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    del talent_details['is_deleted']
    del talent_details['created_at']
    del talent_details['updated_at']

    return talent_details
