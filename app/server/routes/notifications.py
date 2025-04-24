from typing import Any, Optional

from fastapi import APIRouter, Body, Depends

from app.response_schemas import notification_response
from app.server.services import notifications
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/notifications/all', responses=notification_response.json_response_schemas['notifications_all_response_schema.json'])
async def list_all_notifications_handler(
    team_id: Optional[str] = None,
    priorities: list[enums.NotificationFilter] = Body([], embed=True),
    page: int = 1,
    page_size: int = 10,
    token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT])),
) -> dict[str, Any]:
    """
    Retrieve all notifications based on the specified filters and pagination parameters.

    ### Args:
    - **team_id (Optional[str])**: The ID of the team for which to retrieve notifications. Defaults to an empty string.
    - **priority_filter (enums.NotificationFilterQuery)**: The filter to apply to the notifications based on their priority. Defaults to None.
    - **page (int)**: The page number of the notifications to retrieve. Defaults to 1.
    - **page_size (int)**: The number of notifications to retrieve per page. Defaults to 10.
    - **token (Depends)**: The JWT authentication token.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status of the operation ('SUCCESS') and the retrieved notifications data.
    """

    data = await notifications.list_all_notifications(team_id, priorities, page, page_size, token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/notifications/polling', responses=notification_response.json_response_schemas['notifications_polling_response_schema.json'])
async def notifications_polling_handler(team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Asynchronous function for polling notifications.

    ### Args:
    - **team_id (Optional[str])**: The ID of the team. Defaults to None.
    - **token**: The JWT authentication token.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing status and notification data.
    """

    data = await notifications.poll(team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.put('/notifications/mark-as-read', responses=notification_response.json_response_schemas['notifications_mark-as-read_response_schema.json'])
async def notifications_mark_as_read_handler(notification_id: str, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Async function to mark a notification as read.

    ### Args:
    - **notification_id (str)**: The ID of the notification to mark as read.
    - **token (str, optional)**: The JWT token for authentication. Defaults to Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT])).

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status and data of the operation.
    """

    data = await notifications.mark_as_read(notification_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.put('/notifications/mark-all-as-read', responses=notification_response.json_response_schemas['notifications_mark-all-as-read_response_schema.json'])
async def notifications_mark_all_as_read_handler(team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    An asynchronous function to mark all notifications as read.

    ### Args:
    - **team_id (Optional[str])**: The ID of the team for which notifications will be marked as read.
    - **token (Depends)**: The JWT token for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status of the operation and the resulting data.
    """

    data = await notifications.mark_all_as_read(team_id, token)

    return {'status': 'SUCCESS', 'data': data}
