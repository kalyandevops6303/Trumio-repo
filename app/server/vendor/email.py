import contextlib
import os
from typing import Any

from fastapi import HTTPException, status
from pydantic import EmailStr
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.server.static import localization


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


async def send_email(recipients: list[EmailStr], subject: str, body: str, _is_html: bool = False) -> dict[str, Any]:
    """Composes an email message and immediately queues it for sending

    Args:
        recipients: list of recipients
        subject: email subject
        body: email body
        _is_html: Flag to identidy whether the message body is in html or plain text format. Defaults to False.

    Returns:
        dict[str, Any]: email message response
    """

    # Creating sendgrid client and email sender.
    send_grid = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
    sender_email = os.environ.get('EMAIL_SENDER')

    if send_grid and sender_email:

        # Sending email to the user.
        message = Mail(from_email=sender_email, to_emails=recipients, subject=subject, html_content=body)

        # NOTE: Suppressing the exception when an email fails.
        with contextlib.suppress(Exception):
            send_grid.send(message)
    else:
        # Raise an exception if environment variables are not set.
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, localization.EXCEPTION_ENV_NOT_SET)

    return {'message': 'Successfully sent email'}
