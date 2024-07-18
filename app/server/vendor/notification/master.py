# mypy: ignore-errors
# pylint: skip-file

import asyncio
from typing import Any, Optional

from fastapi import HTTPException, status
from sendgrid.helpers.mail import To

import app.server.database.core_data as core_service
from app.server.logger.custom_logger import logger
from app.server.models.custom_types import EmailStr
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.utils import template_util
from app.server.vendor.email import send_email as send_email_notifications
from app.server.vendor.email import send_email_notifications_via_template
from app.server.vendor.fcm import send_all as send_app_notifications
from app.server.vendor.notification import models


class Notification:
    def __repr__(self):
        """Return a string representation of the object"""

        return 'Send different kinds of notifications to users'

    def __init__(
        self,
        notification_type: str,
        from_entity_id: str = '',
        to_entity_ids: list[str] = [],
        to_entity_emails: list[EmailStr] = [],
        to_cc_emails: Optional[list[EmailStr]] = None,
        metadata: dict[str, Any] = {},
    ):
        """Initializes a new instance of the class"""

        self.notification_type = notification_type
        self.notifications_info = None
        self.from_entity_id = from_entity_id
        self.to_entity_ids = to_entity_ids
        self.to_entity_emails = to_entity_emails
        self.to_cc_emails = to_cc_emails
        self.metadata = metadata

    async def get_notification_types(self):
        """Retrieves all notification types that are not deleted"""

        self.notifications_info = await core_service.query_read_all(collection_name=Collections.BASE_NOTIFICATIONS, aggregate=[{'$match': {'is_deleted': False}}])
        return [info['notification_type'] for info in self.notifications_info if info['notification_type']]

    async def validate_notification_type(self):
        """Validates the notification type"""

        if self.notification_type not in await self.get_notification_types():
            raise HTTPException(status_code=status.HTTP_406_NOT_ACCEPTABLE, detail='Invalid notification type!')

        return [info for info in self.notifications_info if info['notification_type'] == self.notification_type][0]

    async def get_from_entity_info(self):
        """Get user data of the entity that sent the notification"""

        aggregate = [{'$match': {'_id': self.from_entity_id}}]
        aggregate.extend(self.get_user_details_aggregate())
        return await core_service.query_read_all(collection_name=Collections.USERS, aggregate=aggregate)

    async def get_to_entity_ids_info(self):
        """Get user data of the entity that will receive the notifications using ids"""

        aggregate = [{'$match': {'_id': {'$in': self.to_entity_ids}}}]
        aggregate.extend(self.get_user_details_aggregate())
        return await core_service.query_read_all(collection_name=Collections.USERS, aggregate=aggregate)

    async def get_to_entity_emails_info(self):
        """Get user data of the entity that will receive the notifications using emails"""

        potential_user_emails = []
        aggregate = [{'$match': {'email': {'$in': self.to_entity_emails}}}]
        aggregate.extend(self.get_user_details_aggregate())
        users_data = await core_service.query_read_all(collection_name=Collections.USERS, aggregate=aggregate)
        user_emails = [user_data['email'] for user_data in users_data]
        for email in self.to_entity_emails:
            if email not in user_emails:
                potential_user_emails.append(email)

        return users_data, potential_user_emails

    def get_user_details_aggregate(self):
        """Retrieves the aggregate user details"""

        return [
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': '_id', 'foreignField': 'user_id', 'as': 'client_details'}},
            {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.TALENT_INFO, 'localField': '_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
            {'$unwind': {'path': '$talent_details', 'preserveNullAndEmptyArrays': True}},
        ]

    def replace_string_values(self, string: str, metadata: dict[str, Any]):
        """Replaces all occurrences of placeholder in a string"""

        for data in metadata.keys():
            string = string.replace(f'({data})', metadata[data])

        return string

    def create_email_notification_payload(
        self,
        notification_type: str,
        notification_info: dict[str, Any],
        message: str,
        path: str,
        title: str,
        subject: str,
        from_entity_info: dict[str, Any],
        to_entity_info: dict[str, Any],
        metadata: dict[str, Any],
    ):
        """Creates an email notification payload that will be saved in the database"""

        return models.EmailNotificationCreate(
            priority=notification_info['priority'],
            notification_type=notification_type,
            subject=subject,
            title=title,
            message=message,
            trigger_type=enums.TriggerType.MANUAL.value if from_entity_info else enums.TriggerType.AUTOMATED.value,
            path=path,
            from_entity=models.User(
                user_id=from_entity_info[0]['_id'] if from_entity_info else '', user_type=from_entity_info[0]['user_type'] if from_entity_info else enums.Entities.SYSTEM.value
            ).dict(),
            to_entity=models.User(user_id=to_entity_info['_id'], user_type=to_entity_info['user_type']).dict(),
            metadata=metadata,
        ).dict()

    def create_app_notification_payload(
        self, notification_type: str, notification_info: dict[str, Any], message: str, path: str, from_entity_info: dict[str, Any], to_entity_info: dict[str, Any], metadata: dict[str, Any]
    ):
        """Creates an app notification payload that will be saved in the database"""

        return models.AppNotificationCreate(
            topic=f'u{to_entity_info["_id"]}',
            priority=notification_info['priority'],
            notification_type=notification_type,
            title=notification_info['app_info']['title'],
            message=message,
            path=path,
            from_entity=models.User(
                user_id=from_entity_info[0]['_id'] if from_entity_info else '', user_type=from_entity_info[0]['user_type'] if from_entity_info else enums.Entities.SYSTEM.value
            ).dict(),
            to_entity=models.User(user_id=to_entity_info['_id'], user_type=to_entity_info['user_type']).dict(),
            trigger_type=enums.TriggerType.MANUAL.value if from_entity_info else enums.TriggerType.AUTOMATED.value,
            metadata=metadata,
        ).dict()

    def create_notifications_from_ids(
        self,
        to_entities_info: dict[str, Any],
        notification_info: dict[str, Any],
        email_message: str,
        email_path: str,
        email_title: str,
        email_subject: str,
        app_message: str,
        app_path: str,
        from_entity_info: dict[str, Any],
    ):
        """Create notifications from the given IDs"""

        to_entities_email, email_notifications, app_notifications = [], [], []

        for to_entity_info in to_entities_info:
            if 'EMAIL' in notification_info['channels']:
                email_notification = self.create_email_notification_payload(
                    notification_type=self.notification_type,
                    notification_info=notification_info,
                    message=email_message,
                    path=email_path,
                    title=email_title,
                    subject=email_subject,
                    from_entity_info=from_entity_info,
                    to_entity_info=to_entity_info,
                    metadata=self.metadata,
                )
                to_entities_email.append(
                    To(
                        email=to_entity_info['email'],
                        # ---------- 'name' argument is preheader in the email ----------
                        name=f'{to_entity_info["client_details"]["first_name"]} {to_entity_info["client_details"]["last_name"]}'
                        if to_entity_info['user_type'] == enums.Entities.CLIENT.value
                        else f'{to_entity_info["talent_details"]["first_name"]} {to_entity_info["talent_details"]["last_name"]}',
                        # ---------- Data that will replace the placeholders in the email ----------
                        dynamic_template_data={
                            'name': to_entity_info['client_details']['first_name'] if to_entity_info['user_type'] == enums.Entities.CLIENT.value else to_entity_info['talent_details']['first_name'],
                            'subject': email_subject,
                            'title': email_title,
                            'message': email_message,
                            'path': email_path,
                            'cta_text': notification_info['email_info']['cta_text'] if notification_info['email_info'].get('cta_text') else 'Go To Trumio',
                        },
                    )
                )
                email_notifications.append(email_notification)

            if 'APP' in notification_info['channels']:
                app_notification = self.create_app_notification_payload(
                    notification_type=self.notification_type,
                    notification_info=notification_info,
                    message=app_message,
                    path=app_path,
                    from_entity_info=from_entity_info,
                    to_entity_info=to_entity_info,
                    metadata=self.metadata,
                )
                app_notifications.append(app_notification)

        return to_entities_email, email_notifications, app_notifications

    def create_notifications_from_emails(
        self, potential_user_emails: list[EmailStr], notification_info: dict[str, Any], email_message: str, email_path: str, email_title: str, email_subject: str, from_entity_info: dict[str, Any]
    ):
        """Create notifications for potential users from a list of email addresses"""

        potential_user_temp_data = {}
        to_entities_email, email_notifications = [], []

        # ---------- Create the payload for email and app notifications for emails ----------
        for email in potential_user_emails:
            potential_user_temp_data = {'_id': email, 'user_type': enums.Entities.OUTSIDER.value}
            email_notification = self.create_email_notification_payload(
                notification_type=self.notification_type,
                notification_info=notification_info,
                message=email_message,
                path=email_path,
                title=email_title,
                subject=email_subject,
                from_entity_info=from_entity_info,
                to_entity_info=potential_user_temp_data,
                metadata=self.metadata,
            )
            to_entities_email.append(
                To(
                    email=email,
                    # ---------- Data that will replace the placeholders in the email ----------
                    dynamic_template_data={
                        'name': 'user',
                        'subject': email_subject,
                        'title': email_title,
                        'message': email_message,
                        'path': email_path,
                        'cta_text': notification_info['email_info']['cta_text'] if notification_info['email_info'].get('cta_text') else 'Go To Trumio',
                    },
                )
            )
            email_notifications.append(email_notification)
            potential_user_temp_data.clear()

        return to_entities_email, email_notifications

    async def send_notifications(self, store_email_notification=True):
        """Sends notifications to the specified entities"""
        # Create a function for all the logic that is asynchronous and then call it via create_task
        notification_info = await self.validate_notification_type()
        from_entity_info = await self.get_from_entity_info()
        to_entities_info = await self.get_to_entity_ids_info()
        to_entity_emails_info, potential_user_emails = await self.get_to_entity_emails_info()
        to_entities_info.extend(to_entity_emails_info)
        email_message = self.replace_string_values(string=notification_info['email_info']['message'], metadata=self.metadata)
        app_message = self.replace_string_values(string=notification_info['app_info']['message'], metadata=self.metadata)
        email_path = self.replace_string_values(string=notification_info['email_info']['path'], metadata=self.metadata)
        app_path = self.replace_string_values(string=notification_info['app_info']['path'], metadata=self.metadata)
        email_title = self.replace_string_values(string=notification_info['email_info']['title'], metadata=self.metadata)
        email_subject = self.replace_string_values(string=notification_info['email_info']['subject'], metadata=self.metadata)

        to_entities_email, email_notifications, app_notifications = self.create_notifications_from_ids(
            to_entities_info=to_entities_info,
            notification_info=notification_info,
            email_message=email_message,
            email_path=email_path,
            email_title=email_title,
            email_subject=email_subject,
            app_message=app_message,
            app_path=app_path,
            from_entity_info=from_entity_info,
        )

        notifications_from_emails_data = self.create_notifications_from_emails(
            potential_user_emails=potential_user_emails,
            notification_info=notification_info,
            email_message=email_message,
            email_path=email_path,
            email_title=email_title,
            email_subject=email_subject,
            from_entity_info=from_entity_info,
        )
        to_entities_email.extend(notifications_from_emails_data[0])
        email_notifications.extend(notifications_from_emails_data[1])

        # ---------- Send email notifications ----------
        if email_notifications:
            if store_email_notification:
                await core_service.create_many(Collections.EMAIL_NOTIFICATIONS, email_notifications)
            if notification_info['email_info']['template_id']:
                await send_email_notifications_via_template(to_emails=to_entities_email, to_cc_emails=self.to_cc_emails, template_id=notification_info['email_info']['template_id'])
            else:
                template_body = await template_util.get_template('app/server/templates/email_notification.html', title=notification_info['email_info']['title'], message=email_message)
                await send_email_notifications(recipients=to_entities_email, subject=notification_info['email_info']['subject'], body=template_body, is_html=True)

        # ---------- Send app notifications ----------
        if app_notifications:
            await core_service.create_many(Collections.APP_NOTIFICATIONS, app_notifications)
            await send_app_notifications(title=notification_info['app_info']['title'], message=app_message, topics=self.to_entity_ids)

    def send_background_notifications(self):
        """Sends notifications to the specified entities in the background"""

        try:
            asyncio.create_task(self.send_notifications())
        except Exception as error:
            logger.error(f'Failed to send notifications: {error}')
