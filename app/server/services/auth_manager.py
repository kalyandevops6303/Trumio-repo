import asyncio
from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.auth import EmailLoginRequest, ForgotPasswordChangeRequest, ForgotPasswordCreateRequest
from app.server.models.otp_models import EmailOtpCreateDB, PhoneOtpCreateDB, PhoneOtpCreateRequest, PhoneOtpVerifyRequest
from app.server.models.passport import PassportCreateDB, PassportCreateRequest, PassportUpdateDB
from app.server.models.user_tokens import UserTokensCreateDB
from app.server.models.users import EmailCreateRequest, EmailVerifyRequest, UserCreateDB, UserUpdateDB
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import crypto_utils, date_utils, otp_utils, password_utils, token_util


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


async def create_phone_otp(params: PhoneOtpCreateRequest, token: dict[str, Any]) -> dict[str, Any]:
    """
    Creates a One-Time Password (OTP) for a given phone number and sends it to the user. If the phone number is already
    associated with another user, raises an HTTPException.

    Args:
        params: A `PhoneOtpCreateRequest` object with phone number and country code.
        token: A dictionary with user_id and user_type.

    Returns:
        A dictionary with a message indicating that the OTP was sent successfully.

    Raises:
        HTTPException: If the phone number is already associated with another user.
    """
    phone_data = params.dict()

    existing_phone_data_user = await core_service.read_one(Collections.USERS, data_filter={'country_code': phone_data['country_code'], 'phone': phone_data['phone']})

    if existing_phone_data_user and existing_phone_data_user['_id'] != token['user_id']:
        raise HTTPException(status.HTTP_409_CONFLICT, localization.EXCEPTION_PHONE_IN_USE)

    existing_otp = await core_service.read_one(Collections.PHONE_OTP_COLLECTION, data_filter={'country_code': phone_data['country_code'], 'phone': phone_data['phone'], 'is_used': False})

    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.PHONE_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    (otp, otp_expiry) = otp_utils.generate_otp(timedelta(minutes=5))

    otp_data = {
        'country_code': phone_data['country_code'],
        'phone': phone_data['phone'],
        'code': otp,
        'is_used': False,
        'expiry': otp_expiry,
        'user_id': token['user_id'],
        'user_type': token['user_type'],
    }

    otp_data = PhoneOtpCreateDB(**otp_data)

    await core_service.create_one(Collections.PHONE_OTP_COLLECTION, otp_data)

    return {'message': 'otp sent successfully'}


async def verify_email_otp(params: EmailVerifyRequest, user_agent: dict[str, Any]) -> dict[str, Any]:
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

    existing_otp['is_used'] = True

    if date_utils.has_expired(existing_otp['expiry']):
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

    user_type = params.user_type

    if user_type not in [enums.Role.CLIENT, enums.Role.TALENT]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_INVALID_USER_TYPE)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
            user_created = await create_user(existing_otp['email'], user_type, True)
            token_created = await create_tokens(user_created['_id'], user_type, user_agent)

    return token_created


async def verify_phone_otp(params: PhoneOtpVerifyRequest, token: dict[str, Any]) -> dict[str, Any]:
    """
    Verifies the phone OTP for a user and saves the phone number.

    Args:
        params: An instance of PhoneOtpVerifyRequest containing the phone OTP verification parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the updated user data after successful verification.

    Raises:
        HTTPException: If the phone OTP does not exist, is invalid, expired, or if the user data is not found.
    """
    params_data = params.dict()

    existing_otp = await core_service.read_one(Collections.PHONE_OTP_COLLECTION, data_filter={'country_code': params_data['country_code'], 'phone': params_data['phone'], 'is_used': False})

    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)

    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    if existing_otp['user_id'] != token['user_id']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    if existing_otp['code'] != params_data['code']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    existing_otp['is_used'] = True

    if date_utils.has_expired(existing_otp['expiry']):
        await core_service.update_one(Collections.PHONE_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

    user_data = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})

    if not user_data or user_data['is_deleted']:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_ID_TOKEN_INVALID)

    checkpoint = enums.Checkpoint.ACCOUNT_DETAILS if user_data['oauth_type'] == enums.OAuthType.NONE else enums.Checkpoint.ACCOUNT_DETAILS

    user_data_updated = UserUpdateDB(country_code=params_data['country_code'], phone=params_data['phone'], phone_verified=True, checkpoint=checkpoint).dict(exclude_none=True)
    return await core_service.update_one(Collections.USERS, user_data['_id'], update={'$set': user_data_updated})


async def create_passport_for_user(params: PassportCreateRequest, token: dict[str, Any]):
    """
    Creates a passport for a user.

    Args:
        params: An instance of PassportCreateRequest containing the passport creation parameters.
        token: A dictionary containing the user's token information.

    Returns:
        None

    Raises:
        HTTPException: If the user is not found or if a passport already exists for the user.
    """
    user_exists = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})

    if not user_exists or user_exists['is_deleted']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_USER_NOT_FOUND)

    passport_exists = await core_service.read_one(Collections.PASSPORT, data_filter={'user_id': token['user_id']})
    if passport_exists:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_PASSWORD_EXISTS)

    passport_data = params.dict()
    hashed_password = crypto_utils.sha256(passport_data['password'])
    passport_data = {'user_id': token['user_id'], 'password': hashed_password, 'user_type': token['user_type']}

    passport_data = PassportCreateDB(**passport_data)

    user_data_updated = UserUpdateDB(checkpoint=enums.Checkpoint.MOBILE_VERIFICATION).dict(exclude_none=True)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.create_one(Collections.PASSPORT, passport_data)
            await core_service.update_one(Collections.USERS, user_exists['_id'], update={'$set': user_data_updated})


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


async def create_tokens(user_id: str, user_type: enums.Role, user_agent: dict[str, Any]):
    """
    Create tokens for a given user ID and user type.

    Args:
        user_id (str): A string representing the user ID.
        user_type (enums.Role): An enumeration representing the user type.

    Returns:
        coroutine: A coroutine that creates and saves the tokens to the database.
    """
    token_payload = {'user_id': user_id, 'user_type': user_type}

    (access_token, access_token_expires) = token_util.create_jwt_token(token_payload)
    (refresh_token, refresh_token_expires) = token_util.create_jwt_token(token_payload, timedelta(days=10), token_type=enums.TokenType.REFRESH)
    token_data = {
        'user_id': user_id,
        'user_type': user_type,
        'access_token': access_token,
        'refresh_token': refresh_token,
        'access_token_expires': access_token_expires,
        'refresh_token_expires': refresh_token_expires,
        'metadata': user_agent,
    }

    token_data = UserTokensCreateDB(**token_data)
    return await core_service.create_one(Collections.ACCESS_TOKENS, token_data)


async def sign_in_handler(params: EmailLoginRequest, user_agent: dict[str, Any]) -> dict[str, Any]:
    """
    A handler function that processes a user's email and password
    and returns a dictionary of tokens.

    Args:
        params: An instance of EmailLoginRequest class that contains a user's email and password.
        user_agent: A dictionary containing information about the user's user agent.
    Returns:
        dict[str, Any]: A dictionary containing information about the generated tokens.
    """
    # Search for user's email in the "users" collection
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': params.email, 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)
    # Search for the user's passport from the "passport" collection
    existing_passport = await core_service.read_one(Collections.PASSPORT, data_filter={'user_id': existing_user['_id']})
    if not existing_passport:
        raise HTTPException(status.HTTP_425_TOO_EARLY, localization.EXCEPTION_PASSWORD_NOT_FOUND)
    # Check the password received from the user input and compare it with the one stored in the passport collection
    password_utils.check_password(params.password, existing_passport['password'])
    token_data = await create_tokens(user_id=existing_user['_id'], user_type=existing_user['user_type'], user_agent=user_agent)
    # Registering latest login date in the background
    asyncio.create_task(core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$set': {'last_login': date_utils.get_current_timestamp()}}))

    return token_data


async def fp_create_email_otp(email: str):
    """
    Creates a new email OTP (One-Time Password) for the given email address.

    Args:
        email (str): The email address for which to create the OTP.
    Returns:
        None
    """
    # Search for the user's email from the "email_otp" collection which is False
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email, 'is_used': False})
    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
    # Create the OTP with 5 minutes as the expiry
    (otp, otp_expiry) = otp_utils.generate_otp(timedelta(minutes=5))
    otp_data = {'email': email, 'code': otp, 'is_used': False, 'expiry': otp_expiry}
    otp_data = EmailOtpCreateDB(**otp_data)

    # TODO: Email / Phone Messaging service has to be integrated

    # Create the new otp in the database
    await core_service.create_one(Collections.EMAIL_OTP_COLLECTION, otp_data)


async def fp_creation_handler(request: ForgotPasswordCreateRequest) -> str:
    """
    Handles the creation of a forgot password request.

    Args:
        request (ForgotPasswordRequest): The request object containing the user's email.
    Returns:
        str: A message confirming that an OTP has been sent to the user's email.
    Raises:
        HTTPException:
            - status.HTTP_404_NOT_FOUND: If the user does not exist.
            - status.HTTP_403_FORBIDDEN: If the user signed up via Google or Facebook authentication.
    """
    # Initializations
    # -----------
    fp_data = request.dict()
    email = fp_data.get('email')
    # -----------
    # Search for user's instance using either email / phone
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': email, 'is_deleted': False})
    # Check if the user exists
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)
    # Check if the user is signed up via google / facebook auth
    if existing_user['oauth_type'] != 'none':
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_DIFFERENT_PROVIDER)

    # Generate OTP
    await fp_create_email_otp(email)

    return f"OTP has been sent to {existing_user['email']}"


async def fp_verification_handler(request: ForgotPasswordChangeRequest) -> str:
    """
    Handles the verification of the OTP code sent to the user's email and updates the user's passport.

    Args:
        request (ForgotPasswordRequest): The request object containing the user's email.
        code (str): The OTP code sent to the user's email.
        passport_from_user (str): The user's new password.
    Returns:
        str: A string containing a success message if the passport update was successful.
    Raises:
        HTTPException: If the OTP does not exist, has been used, or is invalid.
        HTTPException: If the OTP has expired.
        HTTPException: If the user does not exist.
    """
    # Initializations
    # -----------
    fp_data = request.dict()
    email = fp_data.get('email')
    code = fp_data.get('code')
    password = fp_data.get('password')
    # -----------

    # Reading from user's and otp collections
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email, 'is_used': False})

    # OTP validations
    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)
    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)
    if existing_otp['code'] != code:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    # Marking the OTP as used once it has expired or been used 1 time
    existing_otp['is_used'] = True

    # Indicates successful OTP verification
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            # Check if the OTP has expired or not
            if date_utils.has_expired(existing_otp['expiry']):
                await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
                raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)
            # For getting user id
            existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': email, 'is_deleted': False})
            if not existing_user:
                raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)
            # Get the passport data
            passport_data = await core_service.read_one(Collections.USERS, data_filter={'user_id': existing_user['_id'], 'is_deleted': False})
            hashed_password = crypto_utils.sha256(password)
            passport_data = {'user_id': existing_user['user_id'], 'password': hashed_password}
            passport_data = PassportUpdateDB(**passport_data)
            # Update the passport
            await core_service.update_one(Collections.PASSPORT, existing_user['_id'], update={'$set': passport_data})
            # Invalidate email OTP
            await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    return f"Passport has been updated for {existing_user['email']}"
