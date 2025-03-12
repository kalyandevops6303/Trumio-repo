import copy
from typing import Any

from motor.motor_asyncio import AsyncIOMotorClientSession

import app.server.database.core_data as core_service
from app.server.static import constants, enums
from app.server.static.collections import Collections


# pylint: disable=too-many-arguments, too-many-positional-arguments
async def update_secondary_status(
    user_ids: list[str],
    existing_project: dict[str, Any],
    current_timestamp: int,
    next_status: enums.SecondaryStatus,
    log_status: enums.SecondaryStatus = None,
    log_status_section: enums.SecondaryStatusSection = None,
    session: AsyncIOMotorClientSession = None,
):
    """
    Update the secondary status of user_ids in a project.

    Args:
        user_ids: List of user_ids for which secondary status is to be changed
        existing_project: Dictionary containing the existing project details
        current_timestamp: The current timestamp to be logged
        next_status: The next secondary status to be shown to the user
        log_status: The status that needs to be logged
        log_status_section: The section in which status needs to be updated
    """

    secondary_status = existing_project.get('secondary_status', {})

    for user_id in user_ids:
        user_secondary_status = secondary_status.get(user_id, copy.deepcopy(constants.SECONDARY_STATUS_TRACKER_DICT))
        user_secondary_status.update({'next': next_status.value})
        if log_status_section and log_status:
            user_secondary_status.get(log_status_section.value).append({log_status.value: current_timestamp})
        secondary_status[user_id] = user_secondary_status

    await core_service.update_one(Collections.PROJECTS, data_filter={'_id': existing_project['_id']}, update={'$set': {'secondary_status': secondary_status}}, session=session)
