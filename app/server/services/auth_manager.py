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
    Creates and sends a one-time password (OTP) to the given email address. If the email already exists in the USERS
    collection, it raises an HTTPException with status code 409 (Conflict) and a detail message. If there is an existing
    unused OTP for the email, it updates the OTP to used and sends it again. Otherwise, it creates a new OTP and inserts it
    into the EMAIL_OTP_COLLECTION. If the OTP is successfully sent, it returns a dict with a success message.

    :param params: an instance of EmailCreateRequest containing the email address to send the OTP to.
    :type params: EmailCreateRequest
    :return: a dict containing a success message.
    :rtype: dict[str, Any]
    """
    email_data = params.dict()

    existing_email = await core_service.read_one(Collections.USERS, data_filter={'email': email_data['email']})

    if existing_email:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EMAIL_EXISTS)

    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email_data['email'], 'is_used': False})

    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    otp = otp_utils.generate_otp()

    otp_data = {'email': email_data['email'], 'code': otp[0], 'is_used': False, 'expiry': date_utils.get_timestamp(timedelta(minutes=5))}

    otp_data = EmailOtpCreateDB(**otp_data)

    await core_service.create_one(Collections.EMAIL_OTP_COLLECTION, otp_data)

    # TODO: send email logic

    return {'message': 'otp sent successfully'}


async def verify_email_otp(params: EmailVerifyRequest, user_type: enums.Role) -> dict[str, Any]:
    """
    Verify the email OTP provided by the user by checking if it exists in the EMAIL_OTP_COLLECTION.
    If the OTP is found and not used, verify if the code provided matches the OTP and if the OTP has not expired.
    If the OTP is valid, set it to used and create a user and token for the email.

    :param params: An instance of EmailVerifyRequest containing the email and otp supplied by the user.
    :type params: EmailVerifyRequest
    :param user_type: The role of the user to be created.
    :type user_type: enums.Role
    :return: A dictionary containing a success message and the token created for the user.
    :rtype: dict[str, Any]
    :raises HTTPException 404: If the OTP does not exist in the database.
    :raises HTTPException 400: If the OTP is invalid (used, expired, or code does not match).
    """
    param_data = params.dict()

    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': param_data['email'], 'code': param_data['code']})

    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)

    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    if not param_data['code'] == existing_otp['code']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    token_expiry_time = existing_otp['expiry']
    current_time = date_utils.get_current_timestamp()

    if token_expiry_time < current_time:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

    existing_otp['is_used'] = True

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
            user_created = await create_user(existing_otp['email'], user_type, True)
            token_created = await create_tokens(user_created['_id'], user_type)

    return {'message': 'otp verified successfully', 'token': token_created}


async def create_user(email: str, user_type: enums.Role, email_verified: bool = False):
    user_exists = await core_service.read_one(Collections.USERS, data_filter={'email': email})
    if user_exists:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_EMAIL_IN_USE)
    user_data = {'email': email, 'user_type': user_type, 'email_verified': email_verified}
    user_data = UserCreateDB(**user_data)
    user_created = await core_service.create_one(Collections.USERS, user_data)
    return user_created


async def create_tokens(user_id: str, user_type: enums.Role):
    token_payload = {'user_id': user_id, 'user_type': user_type}
    (access_token, access_token_expires) = token_util.create_jwt_token(token_payload, timedelta(minutes=5))
    (refresh_token, refresh_token_expires) = token_util.create_jwt_token(token_payload, token_type=enums.TokenType.REFRESH)
    token_data = {'user_id': user_id, 'access_token': access_token, 'refresh_token': refresh_token, 'access_token_expires': access_token_expires, 'refresh_token_expires': refresh_token_expires}
    token_data = UserTokensCreateDB(**token_data)
    token_created = await core_service.create_one(Collections.ACCESS_TOKENS, token_data)
    return token_created
