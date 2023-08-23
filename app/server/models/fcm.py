from typing import Any, Optional

from app.server.models.generic import BaseModel
from app.server.static import enums


class SubscribeTopic(BaseModel):
    """SubscribeTopic model class to accept fields for subscribing to a topic

    Args:
        BaseModel (class): Model to extend from
    """

    token: str
    old_token: Optional[str]


class UnSubscribeTopic(BaseModel):
    """UnSubscribeTopic model class to accept fields for unsubscribing from a topic

    Args:
        BaseModel (class): Model to extend from
    """

    token: str


class Notification(BaseModel):
    """Notification model class to accept fields for sending push notification to single topic or device token

    Args:
        BaseModel (class): Model to extend from
    """

    custom_payload: dict[str, str]
    title: str
    message: str
    topic: Optional[str]
    device_token: Optional[str]
    is_topic: Optional[bool] = True


class NotificationDB(BaseModel):
    priority: enums.NotificationPriority
    title: str
    message: str
    topic: str
    status: enums.NotificationStatus = enums.NotificationStatus.UNREAD.value
    # This will keep on updating.
    custom_payload: dict[str, Any] = {}
