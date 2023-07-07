from typing import Any

from app.server.config import config
from app.server.vendor.client import sms_client


async def send_sms(phone: str, message: str) -> dict[str, Any]:
    """Sends a text message (SMS message) directly to a phone number

    Args:
        phone (str): phone number with country code prefixed
        message (str): message body

    Returns:
        dict[str, Any]: response
    """
    message_arguments = {'body': message, 'from_': config.TWILIO_NUMBER, 'to': phone}
    sms_client.messages.create(**message_arguments)
    return {'message': 'Successfully sent sms'}
