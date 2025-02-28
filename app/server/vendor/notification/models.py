from typing import Any

from app.server.models.generic import BaseModel
from app.server.static import enums


class User(BaseModel):
    user_id: str = ''  # user id can be an email or a user id based on notification type
    user_type: enums.Entities


class EmailInfo(BaseModel):
    subject: str = ''
    title: str = ''
    message: str = ''
    path: str = ''
    template_id: str = ''


class AppInfo(BaseModel):
    title: str = ''
    message: str = ''
    path: str = ''


class SMSInfo(BaseModel):
    title: str = ''
    message: str = ''
    path: str = ''


class BaseNotificationCreate(BaseModel):
    priority: int
    notification_type: str
    email_info: EmailInfo
    app_info: AppInfo
    sms_info: SMSInfo
    channels: list[str]
    context: str = ''
    reminder_days: int = 0


class EmailNotificationCreate(BaseModel):
    priority: int
    notification_type: str
    subject: str = ''
    title: str
    message: str
    from_entity: User
    to_entity: User
    trigger_type: str
    path: str
    status: enums.NotificationStatus = enums.NotificationStatus.UNREAD
    metadata: dict[str, Any] = {}


class AppNotificationCreate(BaseModel):
    topic: str
    priority: int
    notification_type: str
    title: str
    message: str
    from_entity: User
    to_entity: User
    trigger_type: str
    path: str
    status: enums.NotificationStatus = enums.NotificationStatus.UNREAD
    metadata: dict[str, Any] = {}
