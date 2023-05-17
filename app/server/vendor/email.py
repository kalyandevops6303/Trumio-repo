from typing import Any


def build_email(subject: str, body: str, is_html: bool = False) -> dict[str, Any]:
    """Builds email message payload

    Args:
        subject (str): email subject
        body (str): email body
        is_html (bool, optional): Flag to identidy whether the message body is in html or plain text format. Defaults to False.

    Returns:
        dict[str, Any]: email message data
    """
    charset = 'UTF-8'
    message = {'Body': {}, 'Subject': {'Charset': charset, 'Data': subject}}
    if is_html:
        message['Body']['Html'] = {'Charset': charset, 'Data': body}
    else:
        message['Body']['Text'] = {'Charset': charset, 'Data': body}

    return message


async def send_email(_recipients: list[str], _subject: str, _body: str, _is_html: bool = False) -> dict[str, Any]:
    """Composes an email message and immediately queues it for sending

    Args:
        recipients (list): list of recipients
        subject (str): email subject
        body (str): email body
        is_html (bool, optional): Flag to identidy whether the message body is in html or plain text format. Defaults to False.

    Returns:
        dict[str, Any]: email message response
    """
    # TODO: Implement
    return {'message': 'Successfully sent email'}
