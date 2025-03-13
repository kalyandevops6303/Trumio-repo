# pylint: skip-file

from typing import Any, Optional

from fastapi import HTTPException, status
from firebase_admin import messaging

import app.server.database.core_data as core_service
from app.server.models.fcm import NotificationDB
from app.server.static.collections import Collections
from app.server.vendor.client import firebase_client


async def subscribe_topic(topic: str, token: str, old_token: Optional[str] = None):
    """Subscribes a registration token to an FCM topic. Also it Unsubscribes a registration token from an FCM topic if old_token is provided

    Args:
        topic (str): topic name
        token (str): new device token to register to a topic
        old_token (str, optional): old device token to be sent if refreshed token is available. Defaults to None.

    Returns:
        dict: response
    """

    if old_token:
        messaging.unsubscribe_from_topic([old_token], topic, firebase_client)

    response = messaging.subscribe_to_topic([token], topic, firebase_client)

    if response.failure_count != 0:
        return response.errors[0].reason

    return {'message': 'Successfully subscribed to topic!'}


async def unsubscribe_topic(topic: str, token: str):
    """Unsubscribes a registration token from an FCM topic.

    Args:
        topic (str): topic name
        token (str): device token to un-register from a topic

    Returns:
        dict: response
    """
    response = messaging.unsubscribe_from_topic([token], topic, firebase_client)

    if response.failure_count != 0:
        return response.errors[0].reason

    return {'message': 'Successfully un-subscribed from topic!'}


def construct_web_fcm_data(custom_payload: dict[str, Any], title: str, message: str):
    """Constructs Web specific message payload

    Args:
        custom_payload (dict): A dictionary of data fields. All keys and values in the dictionary must be strings.
        title (str): title
        message (str): message

    Returns:
        messaging.WebpushConfig: Webpush-specific options that can be included in a message.
    """
    return messaging.WebpushConfig(headers={'TTL': '240', 'Urgency': 'high'}, data=custom_payload, notification=messaging.WebpushNotification(title=title, body=message))


def construct_android_fcm_data(custom_payload: dict[str, Any], title: str, message: str):
    """Constructs Android specific message payload

    Args:
        custom_payload (dict): A dictionary of data fields. All keys and values in the dictionary must be strings.
        title (str): title
        message (str): message

    Returns:
        messaging.AndroidConfig: Android-specific options that can be included in a message.
    """
    return messaging.AndroidConfig(ttl=240, priority='high', data=custom_payload, notification=messaging.AndroidNotification(title=title, body=message))


def construct_apns_fcm_data(custom_payload: dict[str, Any], title: str, message: str):
    """Constructs APNS specific message payload

    Args:
        custom_payload (dict): A dictionary of data fields. All keys and values in the dictionary must be strings.
        title (str): title
        message (str): message

    Returns:
        messaging.APNSConfig: APNS-specific options that can be included in a message.
    """
    return messaging.APNSConfig(
        payload=messaging.APNSPayload(
            aps=messaging.Aps(sound=messaging.CriticalSound(name='default', critical=True), content_available=True, custom_data=custom_payload, alert=messaging.ApsAlert(title=title, body=message))
        )
    )


def get_message(custom_payload: dict[str, Any], title: str, message: str, topic: str = None, device_token: str = None):
    """
    Creates a Firebase Cloud Messaging (FCM) message for sending push notifications to a device or a topic.

    Args:
        custom_payload: A dictionary containing custom key-value pairs to be included in the message payload.
        title: The title of the push notification.
        message: The message to be included in the push notification.
        topic: The topic to which the message should be sent. Required if `is_topic` is `True`. Defaults to `None`.
        device_token: The device token to which the message should be sent. Required if `is_topic` is `False`. Defaults to `None`.
    Raises:
        HTTPException: If the required arguments are not provided.
    Returns:
        A message to be sent to Firebase Cloud Messaging.
    """

    if not topic:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='topic value cannot be empty as the is_topic flag is set to True')

    if not custom_payload:
        custom_payload = {}

    return messaging.Message(
        topic=topic,
        token=device_token,
        webpush=construct_web_fcm_data(custom_payload, title, message),
        android=construct_android_fcm_data(custom_payload, title, message),
        apns=construct_apns_fcm_data(custom_payload, title, message),
    )


async def send(title: str, message: str, topic: str = None, device_token: str = None, custom_payload: dict[str, Any] = None):
    """
    Sends a notification message to a device or topic using Firebase Cloud Messaging service.

    Args:
        custom_payload: A dictionary of custom key-value pairs to include in the message payload.
        title: The title of the notification message.
        message: The body of the notification message.
        topic: The name of the topic to send the message to. Required if is_topic is True. Defaults to None.
        device_token: The device registration token to send the message to. Required if is_topic is False. Defaults to None.
    Returns:
        A dictionary with the status of the message sent and its ID.
    """

    if not topic:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Topic cannot be empty!')

    if custom_payload is None:
        custom_payload = {}

    push_message = get_message(custom_payload, title, message, f'u{topic}', device_token)

    return {'message': 'Notification sent', 'message_id': messaging.send(push_message, app=firebase_client)}


async def send_all(title: str, message: str, topics: list[str] = [], device_tokens: list[str] = [], custom_payload: dict[str, Any] = None) -> dict[str, Any]:
    """
    Sends a notification to multiple recipients.

    Args:
        title: The title of the notification.
        message: The content of the notification.
        topics: A list of topics to send the notification to.
        device_tokens: A list of device tokens to send the notification to.
        custom_payload: A dictionary of custom payload to include in the notification.
    Returns:
        A dictionary containing the result of the notification sending process.
    """

    if not topics:
        return {}

    if custom_payload is None:
        custom_payload = {}

    push_messages = []
    notifications = []

    if topics:
        for topic in topics:
            notification = {'topic': f'u{topic}', 'title': title, 'message': message, 'custom_payload': custom_payload}
            notification = NotificationDB(**notification).model_dump()
            notifications.append(notification)
            push_messages.append(get_message(custom_payload, title, message, f'u{topic}'))
        await core_service.create_many(Collections.NOTIFICATIONS, notifications)
    else:
        for device_token in device_tokens:
            push_messages.append(get_message(custom_payload, title, message, device_token))

    result = messaging.send_all(push_messages, app=firebase_client)

    return {'message': 'Notification(s) sent', 'results': result.responses, 'success_count': result._success_count}
