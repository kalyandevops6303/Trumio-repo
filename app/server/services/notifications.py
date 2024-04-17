# pylint: skip-file

from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services import validations
from app.server.static import constants, enums
from app.server.static.collections import Collections


async def list_all_notifications(team_id: Optional[str], priorities: Optional[list[enums.NotificationFilter]], page: int, page_size: int, token: dict[str, Any]) -> dict[str, Any]:
    """
    Retrieves a list of notifications based on the specified filters.

    Args:
        team_id (Optional[str]): The ID of the team to filter notifications by. Defaults to None.
        priority_filter (enums.NotificationFilterQuery): The priority filter to apply to the notifications.
        page (int): The page number of the results to retrieve.
        page_size (int): The number of results to retrieve per page.
        token (dict[str, Any]): The user token containing the user ID.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved notifications.
    """

    aggregate_query: list[dict[str, Any]] = [{'$match': {'to_entity.user_id': token['user_id']}}, {'$sort': {'created_at': -1}}]
    if team_id:
        aggregate_query.append({'$match': {'metadata.switch_team_id': team_id}})
    if priorities:
        aggregate_query.append({'$match': {'priority': {'$in': priorities}}})

    aggregate_query.append({'$project': constants.NOTIFICATION_PROJECTION})

    return await core_service.query_read(Collections.APP_NOTIFICATIONS, aggregate_query, page=page, page_size=page_size, paging_data=True)


async def poll(team_id: Optional[str], token: dict[str, Any]):
    """
    Asynchronously polls notifications for a given team and user token.

    Args:
        team_id (Optional[str]): The ID of the team to which the notifications belong.
        token (dict[str, Any]): The user token containing necessary information.

    Returns:
        dict: A dictionary containing the count of unread notifications for the user.
    """

    if team_id and token['user_type'] == enums.Role.CLIENT.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot set team ID!')

    existing_user = await validations.resolve_user(token)

    data_filter = {'to_entity.user_id': existing_user['user_id'], 'status': enums.NotificationStatus.UNREAD}

    if team_id:
        await validations.check_team(team_id)
        await validations.check_team_member(team_id, existing_user['user_id'])

        # Only fetch notifications for the team
        data_filter.update({'metadata.switch_team_id': team_id})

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

    data_filter = {'_id': notification_id, 'status': enums.NotificationStatus.UNREAD}
    try:
        await core_service.update_one(Collections.APP_NOTIFICATIONS, data_filter=data_filter, update={'$set': {'status': enums.NotificationStatus.READ}})
    except:
        pass

    return {'message': 'The notification is marked as read'}


async def mark_all_as_read(team_id: Optional[str], token: dict[str, Any]):
    """
    Mark a notification as read.

    Args:
        notification_id (str): The ID of the notification to mark as read.
        token (dict[str, Any]): The user token for authentication.

    Returns:
        dict: A message indicating that the notification is marked as read.
    """

    if team_id and token['user_type'] == enums.Role.CLIENT.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot set team ID!')

    existing_user = await validations.resolve_user(token)

    # The clients / talents filter where switch_team_id is not set
    # data_filter = {'to_entity.user_id': existing_user['user_id'], 'status': 'UNREAD', '$or': [{'metadata.switch_team_id': {'$exists': False}}, {'metadata.switch_team_id': {'$eq': ''}}]}
    data_filter = {'to_entity.user_id': existing_user['user_id'], 'status': 'UNREAD'}

    if team_id:
        data_filter = {'to_entity.user_id': existing_user['user_id'], 'status': 'UNREAD', 'metadata.switch_team_id': {'$exists': True, '$ne': ''}}

    await core_service.update_many(Collections.APP_NOTIFICATIONS, data_filter=data_filter, update={'$set': {'status': enums.NotificationStatus.READ}})

    return {'message': 'All notifications are marked as read'}
