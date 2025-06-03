# pylint: skip-file

from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services import validations
from app.server.static import constants, enums, localization
from app.server.static.collections import Collections


async def list_all_notifications(priorities: Optional[list[enums.NotificationFilter]], page: int, page_size: int, token: dict[str, Any]) -> dict[str, Any]:
    """
    Retrieves a list of notifications based on the specified filters.

    Args:
        priority_filter (enums.NotificationFilterQuery): The priority filter to apply to the notifications.
        page (int): The page number of the results to retrieve.
        page_size (int): The number of results to retrieve per page.
        token (dict[str, Any]): The user token containing the user ID.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved notifications.
    """

    aggregate_query: list[dict[str, Any]] = [{'$match': {'to_entity.user_id': token['user_id']}}, {'$sort': {'created_at': -1}}]
    if priorities:
        aggregate_query.append({'$match': {'priority': {'$in': priorities}}})

    aggregate_query.append({'$project': constants.NOTIFICATION_PROJECTION})

    return await core_service.query_read(Collections.APP_NOTIFICATIONS, aggregate_query, page=page, page_size=page_size, paging_data=True)


async def poll(token: dict[str, Any]):
    """
    Asynchronously polls notifications for a given user token.

    Args:
        token (dict[str, Any]): The user token containing necessary information.

    Returns:
        dict: A dictionary containing the count of unread notifications for the user.
    """

    existing_user = await validations.resolve_user(token)

    data_filter = {'to_entity.user_id': existing_user['user_id'], 'status': enums.NotificationStatus.UNREAD}

    notifications = await core_service.count(Collections.APP_NOTIFICATIONS, data_filter=data_filter)

    return {'unread_notifications_count': notifications['count']}


async def mark_as_read(notification_id: str, token: dict[str, Any]):
    """
    Mark a notification as read.

    Args:
        notification_id (str): The ID of the notification to mark as read.
        token (dict[str, Any]): The user token for authentication.

    Returns:
        dict: A message indicating that the notification is marked as read.
    """

    await validations.resolve_user(token)

    existing_notification = await core_service.read_one(Collections.APP_NOTIFICATIONS, data_filter={'_id': notification_id})
    if not existing_notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_NOTIFICATION_NOT_FOUND)

    data_filter = {'_id': notification_id, 'status': enums.NotificationStatus.UNREAD}
    try:
        await core_service.update_one(Collections.APP_NOTIFICATIONS, data_filter=data_filter, update={'$set': {'status': enums.NotificationStatus.READ}})
    except:
        pass

    return {'message': 'The notification is marked as read'}


async def mark_all_as_read(token: dict[str, Any]):
    """
    Mark a notification as read.

    Args:
        notification_id (str): The ID of the notification to mark as read.
        token (dict[str, Any]): The user token for authentication.

    Returns:
        dict: A message indicating that the notification is marked as read.
    """

    existing_user = await validations.resolve_user(token)

    # The clients / talents filter
    data_filter = {'to_entity.user_id': existing_user['user_id'], 'status': enums.NotificationStatus.UNREAD}

    await core_service.update_many(Collections.APP_NOTIFICATIONS, data_filter=data_filter, update={'$set': {'status': enums.NotificationStatus.READ}})

    return {'message': 'All notifications are marked as read'}
