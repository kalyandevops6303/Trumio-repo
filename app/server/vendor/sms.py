from typing import Any


async def send_sms(_phone: str, _message: str) -> dict[str, Any]:
    """Sends a text message (SMS message) directly to a phone number

    Args:
        phone (str): phone number with country code prefixed
        message (str): message body

    Returns:
        dict[str, Any]: response
    """
    # TODO: Implement
    return {'message': 'Successfully sent sms'}
