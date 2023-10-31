from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services import comet_chat
from app.server.static import localization
from app.server.static.collections import Collections


async def get_user(data_filter: dict[str, Any], validate_only=False, raise_exception=False) -> Optional[dict[str, Any]]:
    """
    Get a user based on the provided data filter.

    Args:
        data_filter (dict[str, Any]): A dictionary containing the filter parameters.
        validate_only (bool, optional): Whether to only validate the user. Defaults to False.
        raise_exception (bool, optional): Whether to raise an exception if the user is not found. Defaults to False.

    Returns:
        dict[str, Any]: A dictionary representing the user data.

    Raises:
        HTTPException: If the user is not found and raise_exception is True.
    """
    user = await core_service.read_one(Collections.USERS, data_filter=data_filter)
    if raise_exception:
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    if validate_only:
        return None
    return user


async def get_comet_chat_user(user_id: str) -> dict[str, Any]:
    return await comet_chat.get_user(user_id)
