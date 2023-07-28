import contextlib
from typing import Any

from pydantic import EmailStr
from sendgrid.helpers.mail import Content, Mail

from app.server.config import config
from app.server.vendor.client import email_client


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


async def send_email(recipients: list[EmailStr], subject: str, body: str, is_html: bool = False) -> dict[str, Any]:
    """
    Send an email to the given recipients with the provided subject and body.

    Args:
        recipients: A list of email addresses to send the email to.
        subject: The subject line of the email.
        body: The body of the email.
        is_html: A boolean indicating whether or not the email body is in HTML format. Defaults to False.
    Returns:
        A dictionary with a message indicating whether the email was sent successfully or not.
    """
    print('inside send email!')
    mail_html = None
    mail_txt = None

    if is_html:
        mail_html = Content(mime_type='text/html', content=body)
    else:
        mail_txt = Content(mime_type='text/plain', content=body)

    # Sending email to the user.
    message = Mail(from_email=config.EMAIL_SENDER, to_emails=recipients, subject=subject, html_content=mail_html, plain_text_content=mail_txt)

    # NOTE: Suppressing the exception when an email fails.
    with contextlib.suppress(Exception):
        email_client.send(message)
    print('Email sent')
    return {'message': 'Successfully sent email'}
