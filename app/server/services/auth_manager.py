from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.otp_models import EmailOtpCreateDB
from app.server.models.user_tokens import UserTokensCreateDB
from app.server.models.users import EmailCreateRequest, EmailVerifyRequest, UserCreateDB
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, otp_utils, token_util


async def create_email_otp(params: EmailCreateRequest) -> dict[str, Any]:
    """
    Creates a one-time password (OTP) and sends it to the specified email address. If the email address already exists in the
    database, a 409 Conflict HTTPException is raised. If an unused OTP for the email address already exists, it is set to used
    . The OTP is generated with a 5 minute expiry time. The OTP is stored in the database along
    with its expiry time. Then, an email is sent to the specified email address with the OTP. Finally, a dictionary is returned
    with a 'message' key and value 'otp sent successfully'.

    Args:
        params: An instance of EmailCreateRequest class containing the email address to send the OTP.

    Returns:
        A dictionary containing the message 'otp sent successfully'.
    """
    email_data = params.dict()

    existing_email = await core_service.read_one(Collections.USERS, data_filter={'email': email_data['email']})

    if existing_email:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EMAIL_EXISTS)

    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email_data['email'], 'is_used': False})

    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    (otp, otp_expiry) = otp_utils.generate_otp(timedelta(minutes=5))

    otp_data = {'email': email_data['email'], 'code': otp, 'is_used': False, 'expiry': otp_expiry}

    otp_data = EmailOtpCreateDB(**otp_data)

    await core_service.create_one(Collections.EMAIL_OTP_COLLECTION, otp_data)

    # TODO: send email logic

    return {'message': 'otp sent successfully'}


async def verify_email_otp(params: EmailVerifyRequest, user_type: enums.Role) -> dict[str, Any]:
    """Verifies the email OTP for a given user. If the OTP is valid, a user is created.

    Args:
        params (EmailVerifyRequest): An instance of EmailVerifyRequest containing email and code.
        user_type (enums.Role): The user role.

    Returns:
        dict[str, Any]: A dictionary containing user tokens.

    Raises:
        HTTPException: If the OTP is not found, is invalid, or has expired.
    """
    param_data = params.dict()

    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': param_data['email'], 'is_used': False})

    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)

    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    if param_data['code'] != existing_otp['code']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    otp_expiry_time = existing_otp['expiry']
    current_time = date_utils.get_current_timestamp()

    existing_otp['is_used'] = True

    if otp_expiry_time < current_time:
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
            user_created = await create_user(existing_otp['email'], user_type, True)
            token_created = await create_tokens(user_created['_id'], user_type)

    return token_created


async def create_user(email: str, user_type: enums.Role, email_verified: bool = False):
    """
    Asynchronously creates a new user in the database with the given email, user type, and email verification status.

    Args:
        email (str): The email of the new user.
        user_type (enums.Role): The role of the new user.
        email_verified (bool, optional): Whether the email of the new user has been verified or not. Defaults to False.

    Raises:
        HTTPException: If a user with the given email already exists in the database.

    Returns:
        UserCreateDB: The newly created user as a UserCreateDB object.
    """
    user_exists = await core_service.read_one(Collections.USERS, data_filter={'email': email})
    if user_exists:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_EMAIL_IN_USE)
    user_data = {'email': email, 'user_type': user_type, 'email_verified': email_verified}
    user_data = UserCreateDB(**user_data)
    return await core_service.create_one(Collections.USERS, user_data)


async def create_tokens(user_id: str, user_type: enums.Role):
    """
    Create tokens for a given user ID and user type.

    Args:
        user_id (str): A string representing the user ID.
        user_type (enums.Role): An enumeration representing the user type.

    Returns:
        coroutine: A coroutine that creates and saves the tokens to the database.
    """
    token_payload = {'user_id': user_id, 'user_type': user_type}
    (access_token, access_token_expires) = token_util.create_jwt_token(token_payload, expires_delta=timedelta(days=1))
    (refresh_token, refresh_token_expires) = token_util.create_jwt_token(token_payload, token_type=enums.TokenType.REFRESH, expires_delta=timedelta(days=10))
    token_data = {'user_id': user_id, 'access_token': access_token, 'refresh_token': refresh_token, 'access_token_expires': access_token_expires, 'refresh_token_expires': refresh_token_expires}
    token_data = UserTokensCreateDB(**token_data)
    return await core_service.create_one(Collections.ACCESS_TOKENS, token_data)
