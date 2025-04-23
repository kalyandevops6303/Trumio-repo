# pylint: skip-file
import asyncio
import uuid
from collections import defaultdict
from datetime import timedelta
from typing import Any, Optional, Union

import bcrypt
from fastapi import HTTPException, Response, status

import app.server.database.core_data as core_service
import app.server.services.comet_chat as comet_chat_service
from app.server.config import config
from app.server.models.auth import DelegateSignupCreateRequest, EmailLoginRequest, ForgotPasswordChangeRequest, ForgotPasswordCreateRequest, ForgotPasswordVerifyRequest
from app.server.models.custom_types import EmailStr
from app.server.models.generic import ObjectId
from app.server.models.otp_models import EmailOtpCreateDB, PhoneOtpCreateDB, PhoneOtpCreateRequest, PhoneOtpVerifyRequest
from app.server.models.passport import PassportCreateDB, PassportCreateRequest, PassportUpdateDB
from app.server.models.user_tokens import RequestTokenCreateDB, UserTokensCreateDB
from app.server.models.users import EmailCreateRequest, EmailVerifyRequest, OrgUserCreateDB, ResetPasswordRequest, UserCreateDB, UserCreateDBV2, UserUpdateDB, UserUpdateDBV2
from app.server.services.features import get_permitted_features_for_user
from app.server.services.validations import check_delegate, check_user
from app.server.static import constants, enums, localization
from app.server.static.collections import Collections
from app.server.static.enums import AccountStatus, Checkpoint, FlexternInvitationType, TokenType
from app.server.utils import crypto_utils, date_utils, otp_utils, token_util
from app.server.vendor import servicebus
from app.server.vendor.sms import send_sms


async def verify_flextern_talent(user_data: dict[str, Any]) -> bool:
    return user_data['is_flextern'] and user_data['user_type'] == enums.Role.TALENT


async def verify_flextern_talent_by_email(user_email: str) -> bool:
    flextern = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            '$or': [{'invitee.user_id': user_email}, {'invitee.email': user_email}],
            'is_deleted': False,
            'invitation_type': {'$in': [enums.FlexternInvitationType.FLEXTERN_TALENT, enums.FlexternInvitationType.FLEXTERN_PROJECT]},
        },
    )
    if flextern:
        return True
    return False


async def verify_flextern_client_by_email(user_email: str) -> bool:
    flextern = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            'invitee.user_id': user_email,
            'is_deleted': False,
            'invitation_type': {'$in': [enums.FlexternInvitationType.FLEXTERN_CLIENT, enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE]},
        },
    )
    if flextern:
        return flextern.get('invitation_type', True)
    return False


async def verify_flextern_client(user_data: dict[str, Any]) -> bool:
    return user_data['is_flextern'] and user_data['user_type'] == enums.Role.CLIENT


async def get_flextern_type(email: str) -> tuple[bool, Union[str, None, bool]]:
    """
    Check if email belongs to flextern talent or client and return invitation_type

    Returns:
        Tuple of (is_flextern, invitation_type)
    """
    if await verify_flextern_talent_by_email(user_email=email):
        return True, FlexternInvitationType.FLEXTERN_TALENT
    if client_type := await verify_flextern_client_by_email(user_email=email):
        return True, client_type
    return False, None


async def verify_email_handler(request: EmailCreateRequest, invitation_token: str, response: Response, user_agent: dict[str, Any]) -> dict[str, Any]:
    # for invitation token to redirect to the appropriate screen
    token_util.verify_jwt_token(invitation_token)
    is_flextern, invitation_type = await get_flextern_type(request.email)
    if is_flextern:
        async with await core_service.get_session() as session:
            async with session.start_transaction():
                user_created = await create_user(request.email, request.user_type, True, is_flextern=True, session=session, app_access_role=invitation_type)
                token_data_response = await create_tokens(user_created['_id'], request.user_type, enums.TokenType.SIGN_UP, user_agent, session=session)

                await core_service.update_many(
                    collection_name=Collections.FLEXTERN_INVITATION,
                    data_filter={'$or': [{'invitee.user_id': request.email}, {'invitee.email': request.email}]},
                    update={'$set': {'invitee.user_id': user_created['_id'], 'user_status': enums.UserStatus.REGISTERED.value}},
                    session=session,
                )

        # Masking additional data.
        # token_data_response = await core_service.read_one(Collections.ACCESS_TOKENS, {'user_id': user_created['_id']})
        keys_required = ['user_id', 'user_type', 'access_token', 'refresh_token', 'access_token_expires', 'refresh_token_expires']

        token_data_response = {key: value for key, value in token_data_response.items() if key in keys_required}

        token_data_response['checkpoint'] = user_created['checkpoint']

        token_data_response['is_flextern'] = True

        response.set_cookie(key='access_token', value=token_data_response['access_token'], httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')
        response.set_cookie(key='refresh_token', value=token_data_response['refresh_token'], httponly=True, max_age=config.REFRESH_TOKEN_VALIDITY * 60, secure=True, samesite='None')
        del token_data_response['access_token']
        del token_data_response['refresh_token']

        return token_data_response

    # for invitation token to redirect to the appropriate screen
    user_exists = await core_service.read_one(Collections.USERS, data_filter={'email': request.email})
    if user_exists:
        if await verify_flextern_talent(user_data=user_exists) or verify_flextern_client(user_data=user_exists):
            async with await core_service.get_session() as session:
                async with session.start_transaction():
                    token_data_response = await create_tokens(user_exists['_id'], request.user_type, enums.TokenType.SIGN_UP, user_agent, session=session)
            keys_required = ['user_id', 'user_type', 'access_token', 'refresh_token', 'access_token_expires', 'refresh_token_expires']

            token_data_response = {key: value for key, value in token_data_response.items() if key in keys_required}

            token_data_response['checkpoint'] = user_exists['checkpoint']
            token_data_response['is_flextern'] = True

            if token_data_response['checkpoint'] in {enums.Checkpoint.ACCOUNT_DETAILS, enums.Checkpoint.PROFILE_DETAILS, enums.Checkpoint.COMPLETE}:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_FLEXTERN_INVITE_EXPIRED)
            response.set_cookie(key='access_token', value=token_data_response['access_token'], httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')
            response.set_cookie(key='refresh_token', value=token_data_response['refresh_token'], httponly=True, max_age=config.REFRESH_TOKEN_VALIDITY * 60, secure=True, samesite='None')
            del token_data_response['access_token']
            del token_data_response['refresh_token']
            return token_data_response
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.FLEXTERN_NOT_FOUND)


async def create_email_otp_handler(request: EmailCreateRequest):
    """
    Asynchronously creates and sends an OTP to the
    provided email address.

    Args:
        request: An EmailCreateRequest object containing the email address and user type.
    Returns:
        A string indicating that the OTP was sent to the provided email address.
    """

    # Email should not already exist.
    existing_email = await core_service.read_one(Collections.USERS, data_filter={'email': request.email})
    if existing_email:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EMAIL_EXISTS)

    # Invalidate previously generated OTP, if found.
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': request.email, 'is_used': False})
    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    # Generate the new OTP.
    (otp, otp_expiry) = otp_utils.generate_otp(timedelta(minutes=5))
    otp_data = {'email': request.email, 'code': otp, 'is_used': False, 'expiry': otp_expiry, 'user_type': request.user_type.value}
    otp_data = EmailOtpCreateDB(**otp_data)

    # Save the new OTP to the database.
    await core_service.create_one(Collections.EMAIL_OTP_COLLECTION, otp_data.model_dump())

    notification_data = {'notification_type': 'EMAIL_OTP_VERIFICATION', 'to_entity_emails': [request.email], 'metadata': {'otp': otp, 'sender_name': 'Trumio'}}

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)

    # notification = Notification(notification_type='EMAIL_OTP_VERIFICATION', to_entity_emails=[request.email], metadata={'otp': otp, 'sender_name': 'Trumio'})
    # notification.send_background_notifications()

    return f'OTP sent to {request.email}.'


async def verify_email_otp_handler(request: EmailVerifyRequest, response: Response, user_agent: dict[str, Any]):
    """
    Verifies the email OTP and creates a new user in the database.

    Args:
        request: An instance of EmailVerifyRequest containing email and code.
        user_agent: A dictionary containing user agent information.
    Returns:
        A dictionary containing tokens and checkpoint.
    Raises:
        HTTPException: If email already exists, OTP does not exist, OTP is invalid, or OTP is expired.
    """

    # Email should not already exist.
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': request.email, 'is_deleted': False, 'checkpoint': {'$ne': 'COMPLETE'}})

    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, localization.EXCEPTION_EMAIL_EXISTS)

    # Check if the OTP is valid.
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': request.email, 'user_type': request.user_type, 'is_used': False})
    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)
    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)
    if request.code != existing_otp['code']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    # Invalidate the current OTP.
    existing_otp['is_used'] = True
    await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
    if date_utils.has_expired(existing_otp['expiry']):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

    # Create the new user after email OTP is validated.
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            user_created = await create_user(existing_otp['email'], request.user_type, True, session=session)
            token_data_response = await create_tokens(user_created['_id'], request.user_type, enums.TokenType.SIGN_UP, user_agent, session=session)

            # This will update all the invitations sent to the user in the database from email to user_id.
            await core_service.update_many(
                collection_name=Collections.REQUESTS,
                data_filter={'request_to.email_id': request.email},
                update={'$set': {'request_to.user_id': user_created['_id'], 'user_status': enums.UserStatus.REGISTERED.value}},
                session=session,
            )

    # Masking additional data.
    # token_data_response = await core_service.read_one(Collections.ACCESS_TOKENS, {'user_id': user_created['_id']})
    keys_required = ['user_id', 'user_type', 'access_token', 'refresh_token', 'access_token_expires', 'refresh_token_expires']

    token_data_response = {key: value for key, value in token_data_response.items() if key in keys_required}

    token_data_response['checkpoint'] = user_created['checkpoint']
    response.set_cookie(key='access_token', value=token_data_response['access_token'], httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    response.set_cookie(key='refresh_token', value=token_data_response['refresh_token'], httponly=True, max_age=config.REFRESH_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    del token_data_response['access_token']
    del token_data_response['refresh_token']

    return token_data_response


async def create_new_password_handler(request: PassportCreateRequest, token: dict[str, Any]):
    """
    Handles the creation of a new password for a user.

    Args:
        request: The request object containing the password to be hashed and stored.
        token: The user's authentication token.
    Raises:
        HTTPException 404: If the user is not found in the database.
        HTTPException 400: If the user already has a password or if the user is a social auth user.
        HTTPException 403: If the user is authenticated by a different provider.
    Returns:
        A dictionary containing a message and updated checkpoint.
    """

    # User should exist in DB with verified email address.
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)

    # Checkpoint should be CREATE_PASSWORD.
    if existing_user['checkpoint'] != enums.Checkpoint.CREATE_PASSWORD.value:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_PASSWORD_EXISTS)

    # It should not be a social auth user.
    if existing_user['oauth_type'] != enums.OAuthType.NONE.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_DIFFERENT_PROVIDER)

    # Create the new password data with hashing.
    hashed_password = crypto_utils.hash_bcrypt(request.password)
    passport_data = {'user_id': existing_user['_id'], 'password': hashed_password, 'user_type': existing_user['user_type']}
    passport_data = PassportCreateDB(**passport_data)

    if await verify_flextern_talent(user_data=existing_user) or await verify_flextern_client(user_data=existing_user):
        # Update the checkpoint to ACCOUNT_DETAILS.
        user_data_updated = UserUpdateDB(checkpoint=enums.Checkpoint.ACCOUNT_DETAILS.value, account_status=AccountStatus.ACTIVE).model_dump(exclude_none=True)
    else:
        # Update the checkpoint to MOBILE_VERIFICATION.
        user_data_updated = UserUpdateDB(checkpoint=enums.Checkpoint.MOBILE_VERIFICATION.value).dict(exclude_none=True)

    # Create the new password instance in the database for the user.
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.create_one(Collections.PASSPORT, passport_data.model_dump(), session=session)
            user_data_updated = await core_service.update_one(Collections.USERS, existing_user['_id'], update={'$set': user_data_updated})

    return {'message': 'Password created.', 'checkpoint': user_data_updated['checkpoint']}


async def create_phone_otp_handler(request: PhoneOtpCreateRequest, token: dict[str, Any]):
    """
    Creates a new phone OTP for the given user.

    Args:
        request: A PhoneOtpCreateRequest object, containing the country code and phone number.
        token: A dictionary object containing the user_id.
    Raises:
        HTTPException 404: If the user is not found in the database.
        HTTPException 403: If the user is not of type MOBILE_VERIFICATION.
    Returns:
        A dictionary object containing a message indicating the OTP has been sent,
        and the user type checkpoint.
    """

    # User should exist when creating the OTP for mobile number.
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id'], 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)

    # Email and phone should be 1:1 for the user.
    existing_phone = await core_service.read_one(Collections.USERS, data_filter={'country_code': request.country_code, 'phone': request.phone})
    if existing_phone:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_PHONE_EXISTS)

    # Checkpoint should be MOBILE_VERIFICATION.
    if existing_user['checkpoint'] != enums.Checkpoint.MOBILE_VERIFICATION.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_FORBIDDEN_ACCESS)

    # Invalidating the previously created OTP for the user, if found.
    existing_otp = await core_service.read_one(Collections.PHONE_OTP_COLLECTION, data_filter={'user_id': existing_user['_id'], 'is_used': False})
    if existing_otp:
        # Wait for at least 60 seconds to generate a new OTP.
        if existing_otp['created_at'] + 60000 > date_utils.get_current_timestamp():
            raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_GENERATED_OTP_WAIT_PERIOD)

        existing_otp['is_used'] = True
        await core_service.update_one(Collections.PHONE_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    # Creating the phone OTP data.
    (otp, otp_expiry) = otp_utils.generate_otp(timedelta(minutes=5))

    otp_data = {
        'country_code': request.country_code,
        'phone': request.phone,
        'code': otp,
        'is_used': False,
        'expiry': otp_expiry,
        'user_id': existing_user['_id'],
        'user_type': existing_user['user_type'],
    }
    otp_data = PhoneOtpCreateDB(**otp_data)

    # Create the new phone OTP in the database.
    await core_service.create_one(Collections.PHONE_OTP_COLLECTION, otp_data.model_dump())

    try:
        await send_sms(request.country_code + request.phone, f'{otp} is your mobile verification code for Trumio. Thank you for registering. (Valid for 5 minutes)')
    except Exception as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, localization.EXCEPTION_PHONE_NOT_IN_USE) from exc

    return {'message': f'OTP sent to ({request.country_code}) {request.phone}', 'checkpoint': existing_user['checkpoint']}


async def verify_phone_otp_handler(request: PhoneOtpVerifyRequest, token: dict[str, Any]):
    """
    Verify the mobile phone number using OTP (One Time Password).

    Args:
        request: A `PhoneOtpVerifyRequest` object representing the user's phone number and OTP.
        token: A dictionary containing a user ID.
    Returns:
        A dictionary containing a message and the new checkpoint.
    Raises:
        HTTPException 404: If the user is not found or OTP is not found.
        HTTPException 400: If the OTP is invalid or expired.
        HTTPException 403: If the user's checkpoint is not MOBILE_VERIFICATION.
    """

    # User should exist when verifying the OTP for mobile number.
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id'], 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)

    # Checkpoint should be MOBILE_VERIFICATION.
    if existing_user['checkpoint'] != enums.Checkpoint.MOBILE_VERIFICATION.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_FORBIDDEN_ACCESS)

    # OTP validations.
    existing_otp = await core_service.read_one(Collections.PHONE_OTP_COLLECTION, data_filter={'user_id': existing_user['_id'], 'is_used': False})
    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)
    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)
    if existing_otp['code'] != request.code:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    # Invalidate the current OTP.
    existing_otp['is_used'] = True
    await core_service.update_one(Collections.PHONE_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
    if date_utils.has_expired(existing_otp['expiry']):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

    # for flexterns the checkpoint will be CREATE_PASSWORD after mobile verification
    if await verify_flextern_talent(user_data=existing_user) or await verify_flextern_client(user_data=existing_user):
        user_data_updated = UserUpdateDBV2(
            country_code=request.country_code,
            country_id=request.country_id,
            phone=request.phone,
            phone_verified=True,
            checkpoint=enums.Checkpoint.CREATE_PASSWORD,
            account_status=AccountStatus.SIGN_UP,
        ).model_dump(exclude_none=True)
    else:

        # Update the user data with the new checkpoint i.e ACCOUNT_DETAILS.
        user_data_updated = UserUpdateDB(
            country_code=request.country_code,
            country_id=request.country_id,
            phone=request.phone,
            phone_verified=True,
            checkpoint=enums.Checkpoint.ACCOUNT_DETAILS.value,
            account_status=AccountStatus.ACTIVE,
        ).model_dump(exclude_none=True)
    user_data_updated = await core_service.update_one(Collections.USERS, existing_user['_id'], update={'$set': user_data_updated})
    # SIGN UP Event published to Event Bus
    asyncio.create_task(send_signup_event_message(user_data_updated))
    return {'message': 'Phone number verified.', 'checkpoint': user_data_updated['checkpoint']}


async def delegate_sign_up(request: DelegateSignupCreateRequest, invitation_token: str, response: Response, user_agent: dict[str, Any]) -> dict[str, Any]:
    """
    Args:
        request: DelegateSignupCreateRequest instance having email and password of delegate
        invitation_token: invitation token for the delegate signup

    Returns:
        dict[str, Any]: Dict of data containing the token and checkpoint.
    """
    token = token_util.verify_jwt_token(invitation_token)

    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': request.email, 'is_deleted': False})
    delegate_invitation = await core_service.read_one(
        Collections.DELEGATE_INVITATIONS, data_filter={'invited_by.user_id': token['invitation_by_user_id'], 'invitee.user_id': request.email, 'user_status': enums.UserStatus.UNREGISTERED.value}
    )

    if not delegate_invitation:
        raise HTTPException(status.HTTP_409_CONFLICT, localization.EXCEPTION_INVITATION_NOT_FOUND)

    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, localization.EXCEPTION_EMAIL_EXISTS)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            user_created = await create_user(
                request.email, enums.Role.CLIENT, True, checkpoint=enums.Checkpoint.MOBILE_VERIFICATION, session=session, app_access_role=delegate_invitation.get('invitation_type')
            )
            token_data_response = await create_tokens(user_created['_id'], enums.Role.CLIENT, enums.TokenType.SIGN_UP, user_agent, session=session)

            # Create the new password data with hashing.
            hashed_password = crypto_utils.hash_bcrypt(request.password)
            passport_data = {'user_id': user_created['_id'], 'password': hashed_password, 'user_type': enums.Role.CLIENT.value}
            passport_data = PassportCreateDB(**passport_data).model_dump()

            await core_service.create_one(Collections.PASSPORT, passport_data.model_dump(), session=session)

            await core_service.update_one(
                Collections.DELEGATE_INVITATIONS,
                data_filter={'_id': delegate_invitation['_id']},
                update={'$set': {'user_status': enums.UserStatus.REGISTERED.value, 'invitee.user_id': user_created['_id']}},
            )
            # This will update all the invitations sent to the user in the database from email to user_id.
            await core_service.update_many(
                collection_name=Collections.REQUESTS,
                data_filter={'request_to.email_id': request.email},
                update={'$set': {'request_to.user_id': user_created['_id'], 'user_status': enums.UserStatus.REGISTERED.value}},
                session=session,
            )

    keys_required = ['user_id', 'user_type', 'access_token', 'refresh_token', 'access_token_expires', 'refresh_token_expires']

    token_data_response = {key: value for key, value in token_data_response.items() if key in keys_required}
    token_data_response['checkpoint'] = user_created['checkpoint']
    response.set_cookie(key='access_token', value=token_data_response['access_token'], httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    response.set_cookie(key='refresh_token', value=token_data_response['refresh_token'], httponly=True, max_age=config.REFRESH_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    del token_data_response['access_token']
    del token_data_response['refresh_token']

    return token_data_response


# pylint: disable=too-many-arguments
async def create_user(
    email: str,
    user_type: enums.Role,
    email_verified: bool = False,
    is_flextern: bool = False,
    session: Any = None,
    checkpoint: Checkpoint = Checkpoint.CREATE_PASSWORD,
    app_access_role: Union[str, None, bool] = None,
) -> dict[str, Any]:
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
    # change checkpoint to mobile verification for flexterns

    user_create_class = UserCreateDB
    if await verify_flextern_talent_by_email(user_email=email) or await verify_flextern_client_by_email(user_email=email):
        checkpoint = Checkpoint.MOBILE_VERIFICATION
        user_create_class = UserCreateDBV2

    user_exists = await core_service.read_one(Collections.USERS, data_filter={'email': email})
    if user_exists:
        return user_exists
    user_data = {'email': email, 'user_type': user_type, 'email_verified': email_verified, 'account_status': enums.AccountStatus.SIGN_UP, 'is_flextern': is_flextern}
    user_data = user_create_class(**user_data)
    user_data.checkpoint = checkpoint
    if isinstance(app_access_role, str):
        access_role = await core_service.read_one(Collections.APP_ROLES, data_filter={'name': app_access_role})
        user_data.app_roles = [access_role['_id']] if access_role else []
    return_data = await core_service.update_one(Collections.USERS, data_filter={'email': email}, update={'$set': user_data.model_dump()}, session=session, upsert=True)
    return_data['checkpoint'] = user_data.checkpoint
    return return_data


async def create_org_user(
    email: str,
    user_type: enums.Role,
    email_verified: bool = False,
    is_flextern: bool = False,
    session: Any = None,
    app_access_role: Union[str, None, bool] = None,
    checkpoint: Checkpoint = Checkpoint.CREATE_PASSWORD,
    list_of_department_id: Optional[list[ObjectId]] = None,
):
    user_create_class = OrgUserCreateDB

    user_data = {'email': email, 'user_type': user_type, 'email_verified': email_verified, 'account_status': enums.AccountStatus.SIGN_UP, 'is_flextern': is_flextern}
    user_data = user_create_class(**user_data)
    user_data.checkpoint = checkpoint
    if list_of_department_id:
        user_data.list_of_department_id = list_of_department_id
    if isinstance(app_access_role, str):
        access_role = await core_service.read_one(Collections.APP_ROLES, data_filter={'name': app_access_role})
        user_data.app_roles = [access_role['_id']] if access_role else []

    return core_service.update_query(Collections.USERS, data_filter={'email': email}, update={'$set': user_data.model_dump()}, upsert=True)


async def create_tokens(user_id: str, user_type: enums.Role, token_type: enums.TokenType, user_agent: dict[str, Any], session: Any = None):
    """
    Create tokens for a given user ID and user type.

    Args:
        user_id (str): A string representing the user ID.
        user_type (enums.Role): An enumeration representing the user type.

    Returns:
        coroutine: A coroutine that creates and saves the tokens to the database.
    """
    token_payload = {'user_id': user_id, 'user_type': user_type, 'token_type': token_type.value}
    if token_type == enums.TokenType.SIGN_UP:
        access_time_validity = config.RESET_PASSWORD_TOKEN_VALIDITY
        refresh_access_token_validity = 5
    else:
        access_time_validity = config.ACCESS_TOKEN_VALIDITY
        refresh_access_token_validity = config.REFRESH_TOKEN_VALIDITY
    (access_token, access_token_expires) = token_util.create_jwt_token(token_payload, timedelta(minutes=access_time_validity), token_type=token_type)
    (refresh_token, refresh_token_expires) = token_util.create_jwt_token(token_payload, timedelta(minutes=refresh_access_token_validity), token_type=token_type)

    token_data = {
        'user_id': user_id,
        'user_type': user_type,
        'access_token': access_token,
        'token_type': token_type,
        'refresh_token': refresh_token,
        'access_token_expires': access_token_expires,
        'refresh_token_expires': refresh_token_expires,
        'metadata': user_agent,
    }

    token_data_to_create = UserTokensCreateDB(**token_data)
    token_data_create_result = await core_service.create_one(Collections.ACCESS_TOKENS, token_data_to_create.model_dump(), options=constants.ACCESS_TOKEN_FIELDS, session=session)
    return token_data if session else token_data_create_result


async def create_reset_password_token(user_id: str, user_type: enums.Role, response: Response, user_agent: dict[str, Any], session: Any = None):
    """
    Creates a new reset password token for a user and invalidates any existing unused tokens.

    Args:
        user_id: A string representing the unique identifier of the user.
        user_type: An enums.Role object representing the role of the user.
        user_agent: A dictionary containing metadata about the user's device and browser.
    Returns:
        A dictionary containing the reset password token data upon successful creation.
    """

    # If found, invalidating the token, that is unused in the db.
    existing_token = await core_service.read_one(Collections.REQUEST_TOKENS, data_filter={'user_id': user_id, 'token_type': enums.TokenType.RESET_PASSWORD.value, 'is_used': False})
    if existing_token:
        existing_token['is_used'] = True
        await core_service.update_one(Collections.REQUEST_TOKENS, existing_token['_id'], update={'$set': existing_token}, session=session)

    # Creating the new reset password token for one time use.
    payload = {'user_id': user_id, 'user_type': user_type}
    (rp_token, _) = token_util.create_jwt_token(payload, timedelta(minutes=config.RESET_PASSWORD_TOKEN_VALIDITY), token_type=enums.TokenType.RESET_PASSWORD)
    rp_token_data = {'user_id': user_id, 'user_type': user_type, 'token': rp_token, 'token_type': enums.TokenType.RESET_PASSWORD.value, 'metadata': user_agent}
    rp_token_data = RequestTokenCreateDB(**rp_token_data)
    response.set_cookie(key='access_token', value=rp_token_data.token, httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')

    await core_service.create_one(Collections.REQUEST_TOKENS, rp_token_data.model_dump(), options=constants.RESET_PASSWORD_TOKEN_FIELDS, session=session)
    return {'user_id': rp_token_data.user_id, 'user_type': rp_token_data.user_type, 'token_type': rp_token_data.token_type, 'is_used': rp_token_data.is_used}


async def check_account_status_validation(existing_user):

    current_time_ms = date_utils.get_current_timestamp()

    # Check if the account is Blocked
    if existing_user['account_status'] == enums.AccountStatus.BLOCKED:

        # Check if more than one hour has passed since the account was last updated
        if 'updated_at' in existing_user:
            updated_at = existing_user['updated_at']
            future_time_to_unblock = date_utils.get_timestamp_from_given_time(updated_at, expires_delta=timedelta(milliseconds=enums.BlockedAccount.ACCOUNT_BLOCKED_DURATION_MS))
            # If more than an hour has passed since 'updated_at', reactivate the account
            if current_time_ms - updated_at >= enums.BlockedAccount.ACCOUNT_BLOCKED_DURATION_MS:
                await core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$set': {'account_status': enums.AccountStatus.ACTIVE, 'retry_count': 0}})
                return existing_user

            raise HTTPException(status.HTTP_403_FORBIDDEN, {future_time_to_unblock, localization.EXCEPTION_ACCOUNT_BLOCKED})

    # Check if the account is inactive
    if existing_user['account_status'] == enums.AccountStatus.INACTIVE:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, localization.EXCEPTION_ACCOUNT_INACTIVE)

    if existing_user['retry_count'] >= config.LOGIN_RETRY_COUNT:
        await core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$set': {'account_status': enums.AccountStatus.BLOCKED}})
        user = await core_service.read_one(Collections.USERS, data_filter={'_id': existing_user['_id']})
        updated_at = user['updated_at']
        future_time_to_unblock = date_utils.get_timestamp_from_given_time(updated_at, expires_delta=timedelta(milliseconds=enums.BlockedAccount.ACCOUNT_BLOCKED_DURATION_MS))
        raise HTTPException(status.HTTP_403_FORBIDDEN, {future_time_to_unblock, localization.EXCEPTION_ACCOUNT_RESTRICTED_INCORRECT_PASSWORD})

    # Check if the account is restricted (e.g. manually restricted for another reason)
    if existing_user['account_status'] == enums.AccountStatus.RESTRICTED:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_ACCOUNT_RESTRICTED)

    # Check if the user is signed up via google / facebook auth.
    if existing_user['oauth_type'] != 'none':
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=f'This email address uses {existing_user["oauth_type"].capitalize()} Sign in')


async def sign_in_handler(params: EmailLoginRequest, user_agent: dict[str, Any], response: Response) -> dict[str, Any]:
    """
    A handler function that processes a user's email and password
    and returns a dictionary of tokens.

    Args:
        params: An instance of EmailLoginRequest class that contains a user's email and password.
        user_agent: A dictionary containing information about the user's user agent.
    Returns:
        A dictionary containing information about the generated tokens.
    """

    # Search for user's email in the "users" collection
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': params.email, 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USERNAME_PASSWORD_INVALID)

    await check_account_status_validation(existing_user)

    # Search for the user's passport from the "passport" collection
    existing_passport = await core_service.read_one(Collections.PASSPORT, data_filter={'user_id': existing_user['_id']})
    token_data_response = await create_tokens(user_id=existing_user['_id'], user_type=existing_user['user_type'], token_type=enums.TokenType.SIGN_UP, user_agent=user_agent)
    user_data = {
        'checkpoint': existing_user['checkpoint'],
        'user_id': existing_user['_id'],
        'user_type': existing_user['user_type'],
        'refresh_token_expires': token_data_response['refresh_token_expires'],
        'access_token_expires': token_data_response['access_token_expires'],
    }
    response.set_cookie(key='access_token', value=token_data_response['access_token'], httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    response.set_cookie(key='refresh_token', value=token_data_response['refresh_token'], httponly=True, max_age=config.REFRESH_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    if existing_user['user_type'] == enums.Role.TALENT or existing_user['user_type'] == enums.Role.CLIENT:
        if await verify_flextern_talent(user_data=existing_user) or await verify_flextern_client(user_data=existing_user):
            user_data['is_flextern'] = True
        else:
            user_data['is_flextern'] = False
    if not existing_passport or enums.Checkpoint.MOBILE_VERIFICATION.value == existing_user['checkpoint'] or enums.Checkpoint.CREATE_PASSWORD.value == existing_user['checkpoint']:
        return user_data
        # raise HTTPException(status.HTTP_425_TOO_EARLY, localization.EXCEPTION_PASSWORD_NOT_FOUND)

    # Check the password received from the user input and compare it with the one stored in the passport collection
    if existing_passport.get('version') == 'v1':
        encrypted_password = crypto_utils.sha256(params.password)
        if encrypted_password != existing_passport['password']:
            await core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$inc': {'retry_count': 1}})
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_USERNAME_PASSWORD_INVALID)
        new_password = crypto_utils.hash_bcrypt(params.password)
        await core_service.update_one(Collections.PASSPORT, data_filter={'user_id': existing_user['_id']}, update={'$set': {'password': new_password, 'version': 'v2'}})
    else:
        has_pwd_matched = True
        try:
            if not bcrypt.checkpw(params.password.encode(), existing_passport['password'].encode()):
                await core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$inc': {'retry_count': 1}})
                has_pwd_matched = False
        except ValueError:
            has_pwd_matched = False
            await core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$inc': {'retry_count': 1}})
        if not has_pwd_matched:
            user = await core_service.read_one(Collections.USERS, data_filter={'_id': existing_user['_id']})
            await check_account_status_validation(user)
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={user['retry_count'], localization.EXCEPTION_USERNAME_PASSWORD_INVALID})

    token_data_response = await create_tokens(user_id=existing_user['_id'], user_type=existing_user['user_type'], token_type=enums.TokenType.BEARER, user_agent=user_agent)

    # Attaching the checkpoint of the user.
    token_data_response['checkpoint'] = existing_user['checkpoint']

    # Registering latest login date in the background
    asyncio.create_task(core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$set': {'last_login': date_utils.get_current_timestamp(), 'retry_count': 0}}))

    chat_response = await comet_chat_service.create_user({'user_id': existing_user['_id'], 'user_type': existing_user['user_type']})
    if not chat_response.get('error'):
        token_data_response['comet_chat_token'] = chat_response['data']['authToken']

    flextern_exists = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.user_id': existing_user['_id'], 'is_deleted': False})
    org_slug_id = ''
    if existing_user['user_type'] == enums.Role.TALENT:
        talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': existing_user['_id']})
        if talent_exists:
            token_data_response['is_flextern'] = True if flextern_exists else False
            # if talent exists and keys exist then update with key values
            if await verify_flextern_talent(user_data=existing_user):
                token_data_response['flextern'] = talent_exists.get('flextern', True)
                token_data_response['trumio_talent'] = talent_exists.get('trumio_talent')
            elif 'trumio_talent' in talent_exists:
                token_data_response['flextern'] = talent_exists.get('flextern', False)
                token_data_response['trumio_talent'] = talent_exists.get('trumio_talent')
            else:
                token_data_response['is_flextern'] = True if await verify_flextern_talent(existing_user) is True else False
        # if talent doesn't exists then keys don't exist, update with check values
        else:
            token_data_response['is_flextern'] = True if await verify_flextern_talent(existing_user) is True else False

    if existing_user['user_type'] == enums.Role.CLIENT.value:
        client_exists = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': existing_user['_id']})
        is_delegate = await check_delegate(existing_user['_id'], bool(flextern_exists))
        token_data_response['is_delegate'] = bool(is_delegate)
        if is_delegate:
            token_data_response['delegate_type'] = is_delegate.get('invitation_type') if is_delegate.get('invitation_type') else enums.DelegateInvitationType.FULL_ACCESS
        org_slug_id = client_exists.get('org_slug_id')
    # todo:add try catch
    user_id = existing_user['_id']

    token_data_response['allowed_features'] = await get_permitted_features_for_user(user_id=user_id, org_slug_id=org_slug_id)

    app_roles = await core_service.read_many(Collections.APP_ROLES, data_filter={'_id': {'$in': existing_user.get('app_roles', [])}})
    token_data_response['app_roles'] = [app_role.get('name') for app_role in app_roles]
    response.set_cookie(key='access_token', value=token_data_response['access_token'], httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    response.set_cookie(key='refresh_token', value=token_data_response['refresh_token'], httponly=True, max_age=config.REFRESH_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    del token_data_response['access_token']
    del token_data_response['refresh_token']

    return token_data_response


async def admin_sign_in_handler(params: EmailLoginRequest, user_agent: dict[str, Any], response: Response) -> dict[str, Any]:
    existing_user = await core_service.read_one(Collections.ADMINS, data_filter={'email': params.email, 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)

    existing_passport = await core_service.read_one(Collections.PASSPORT, data_filter={'user_id': existing_user['_id']})

    if existing_passport.get('version') == 'v1':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_PASSWORD_DEPRECATED)

    has_pwd_matched = True
    try:
        if not bcrypt.checkpw(params.password.encode(), existing_passport['password'].encode()):
            has_pwd_matched = False
    except ValueError:
        has_pwd_matched = False
    if not has_pwd_matched:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_PASSWORD_INVALID)

    token_data_response = await create_tokens(user_id=existing_user['_id'], user_type=existing_user['user_type'], token_type=enums.TokenType.BEARER, user_agent=user_agent)

    return token_data_response


async def logout_handler(token: dict[str, Any], response: Response) -> dict[str, Any]:
    """
    Logs out a user by invalidating all their access tokens.

    Args:
        token: The JWT token data of the user attempting to logout.
        response: The response object to delete the cookies.
    Returns:
        A dictionary object with status message.
    """
    await core_service.update_many(Collections.ACCESS_TOKENS, data_filter={'user_id': token['user_id']}, update={'$set': {'is_deleted': True}})
    response.delete_cookie(key='access_token')
    response.delete_cookie(key='refresh_token')

    return {'message': 'Logged out successfully'}


async def fp_create_email_otp(email: EmailStr):
    """
    Creates a new email OTP (One-Time Password)
    for the given email address.

    Args:
        email: The email address for which to create the OTP.
    Returns:
        None
    """

    # Search for user's instance using either email.
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': email, 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_FORGOT_PASSWORD_EMAIL_NOT_FOUND)

    # Search for the user's email from the "email_otp" collection which is False
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email, 'is_used': False})
    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    # Create the OTP with 5 minutes as the expiry
    (otp, otp_expiry) = otp_utils.generate_otp(timedelta(minutes=5))
    otp_data = {'email': email, 'code': otp, 'is_used': False, 'expiry': otp_expiry, 'user_type': existing_user['user_type']}
    otp_data = EmailOtpCreateDB(**otp_data)

    # Create the new otp in the database
    await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email, 'is_used': False}, update={'$set': otp_data.model_dump()}, upsert=True)

    fp_email_token = await create_fp_request_token(existing_user['_id'], existing_user['user_type'], email)

    # Send the email to the user with the otp.
    # template_body = await template_util.get_template('app/server/templates/email_otp.html', otp_code=otp)
    notification_data = {'notification_type': 'PASSWORD_RESET_REQUEST', 'to_entity_emails': [email], 'metadata': {'otp': otp, 'sender_name': 'Trumio', 'forgot_password_token': fp_email_token}}

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)
    # notification = Notification(notification_type='PASSWORD_RESET_REQUEST', to_entity_emails=[email], metadata={'otp': otp, 'sender_name': 'Trumio'})
    # notification.send_background_notifications()
    # await send_email([email], 'Trumio - Password Reset Request', template_body, is_html=True)


async def create_fp_request_token(user_id: str, user_type: enums.Role, email: str):
    """
    Creates a new forgot password request token for the given user.
    """
    fp_email_token, expiration_time = token_util.create_jwt_token(
        {'email_invited': email, 'user_type': user_type, 'existing_user_id': user_id}, expires_delta=timedelta(hours=1), token_type=enums.TokenType.FORGOT_PASSWORD
    )

    fp_token_data = {
        'user_id': user_id,
        'user_type': user_type,
        'token': fp_email_token,
        'token_type': enums.TokenType.FORGOT_PASSWORD,
        'is_used': False,
        'metadata': {'expiration_time': expiration_time},
    }

    fp_token_data = RequestTokenCreateDB(**fp_token_data)

    await core_service.create_one(Collections.REQUEST_TOKENS, fp_token_data.model_dump())

    return fp_email_token


async def fp_creation_handler(request: ForgotPasswordCreateRequest):
    """
    A handler function that creates a new email OTP (One-Time Password)
    for the given email address for resetting password.

    Args:
        request: A ForgotPasswordCreateRequest object containing the user's email.
    Returns:
        A string indicating that an OTP has been sent to the user's email.
    Raises:
        HTTPException: If the user is not found or if the user is signed up via google / facebook auth.
    """

    # Search for user's instance using either email.
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': request.email, 'is_deleted': False})

    # Check if the user exists.
    if not existing_user:
        return f'OTP has been sent to {request.email}'
        # raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_FORGOT_PASSWORD_EMAIL_NOT_FOUND)

    if existing_user['account_status'] == enums.AccountStatus.INACTIVE:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, localization.EXCEPTION_ACCOUNT_INACTIVE)

    if existing_user['account_status'] == enums.AccountStatus.BLOCKED:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, localization.EXCEPTION_ACCOUNT_BLOCKED)

    if existing_user['account_status'] == enums.AccountStatus.RESTRICTED:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, localization.EXCEPTION_ACCOUNT_RESTRICTED)

    # Check if the user is signed up via google / facebook auth.
    if existing_user['oauth_type'] != 'none':
        raise HTTPException(status.HTTP_403_FORBIDDEN, f'This email address uses {existing_user["oauth_type"].capitalize()} Sign in')

    # Generate OTP.
    await fp_create_email_otp(request.email)

    return f"OTP has been sent to {existing_user['email']}"


async def fp_verification_handler(request: ForgotPasswordVerifyRequest, response: Response, user_agent: dict[str, Any]):
    """
    A handler function that verifies the forgot password OTP entered by the user
    and generates a new reset password token.

    Args:
        request: An instance of ForgotPasswordVerifyRequest representing the email and OTP code.
        user_agent: A dictionary of user agent information.
    Returns:
        A dictionary containing reset password token information.
    """

    # Reading from user's and otp collections
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': request.email, 'is_used': False})

    # OTP validations
    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)
    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)
    if existing_otp['code'] != request.code:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    # Marking the OTP as used once it has expired or been used 1 time
    existing_otp['is_used'] = True

    # Indicates successful OTP verification
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            # Check if the OTP has expired or not
            if date_utils.has_expired(existing_otp['expiry']):
                await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp}, session=session)
                raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

            # For getting user id
            existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': request.email, 'is_deleted': False})
            if not existing_user:
                raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USERNAME_PASSWORD_INVALID)

            # Generate new reset password token
            reset_password_token_data = await create_reset_password_token(existing_user['_id'], existing_user['user_type'], response, user_agent, session=session)

            # Invalidate email OTP in the database so that it can't be used again.
            await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp}, session=session)

    return reset_password_token_data


async def fp_change_handler(request: ForgotPasswordChangeRequest, token_data: dict[str, Any]):
    """
    A handler function that updates the old password with a new one.
    Can also be used for creating a password for a verified email address.

    Args:
        request: The ForgotPasswordChangeRequest model.
        token_data: A dictionary containing token details.
    Returns:
        A string indicating whether the password was created or updated.
    """

    # Initializations.
    action = ''

    # Check if the token exists. If yes, then invalidating it for the user.
    existing_token = await core_service.read_one(Collections.REQUEST_TOKENS, data_filter={'user_id': token_data['user_id'], 'token_type': token_data['token_type'], 'is_used': False})
    if not existing_token:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_AUTHORIZATION_TOKEN_NOT_FOUND)
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            # Check if the user exists with user_id from token.
            existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': token_data['user_id'], 'is_deleted': False})
            if not existing_user:
                raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)

            # Hash the new password using bcrypt.
            hashed_password = crypto_utils.hash_bcrypt(request.new_password)

            # Common password data for creation and updation.
            passport_data = {'user_id': existing_user['_id'], 'password': hashed_password, 'version': 'v2'}

            # Get the existing passport data.
            passport_exists = await core_service.read_one(Collections.PASSPORT, data_filter={'user_id': existing_user['_id']})

            # If passport data is not found, create it.
            if not passport_exists:
                passport_data = PassportCreateDB(**passport_data, user_type=existing_user['user_type'])
                passport_exists = await core_service.create_one(Collections.PASSPORT, passport_data.model_dump(), session=session)
                # Update the checkpoint if the password is not created.
                await core_service.update_one(
                    Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$set': {'checkpoint': enums.Checkpoint.MOBILE_VERIFICATION.value}}, session=session
                )
                action = 'created'
            # Update the passport in the database.
            else:

                is_pwd_same = False
                try:
                    if bcrypt.checkpw(request.new_password.encode(), passport_exists['password'].encode()):
                        is_pwd_same = True
                except ValueError:
                    password_received = crypto_utils.sha256(request.new_password)
                    if password_received == passport_exists['password']:
                        is_pwd_same = True

                if is_pwd_same:
                    raise HTTPException(status.HTTP_400_BAD_REQUEST, 'The new password should be different from the old password')

                passport_data = PassportUpdateDB(**passport_data)
                passport_exists = await core_service.update_one(
                    Collections.PASSPORT, data_filter={'user_id': existing_user['_id']}, update={'$set': passport_data.dict(exclude_none=True)}, session=session
                )

                if existing_user['account_status'] == enums.AccountStatus.SIGN_UP:
                    await core_service.update_one(Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$set': {'retry_count': 0}}, session=session)
                else:
                    await core_service.update_one(
                        Collections.USERS, data_filter={'_id': existing_user['_id']}, update={'$set': {'account_status': enums.AccountStatus.ACTIVE.value, 'retry_count': 0}}, session=session
                    )

                await core_service.delete_many(Collections.ACCESS_TOKENS, {'user_id': existing_user['_id']}, session=session)
                action = 'updated'

            existing_token['is_used'] = True
            await core_service.update_one(Collections.REQUEST_TOKENS, existing_token['_id'], update={'$set': existing_token}, session=session)

    return f'The password has been {action}'


async def reset_password(request: ResetPasswordRequest, token_data: dict[str, Any]):
    """
    A handler function that resets the password for a user.

    Args:
        request: The ResetPasswordRequest model.
        token_data: A dictionary containing token details.
    Returns:
        A string indicating whether the password was reset or not.
    """

    existing_passport = await core_service.read_one(Collections.PASSPORT, data_filter={'user_id': token_data['user_id']})
    if not existing_passport:
        raise HTTPException(status.HTTP_425_TOO_EARLY, localization.EXCEPTION_PASSWORD_NOT_FOUND)

    old_password = existing_passport['password']
    # Check the password received from the user input and compare it with the one stored in the passport collection
    is_match = True
    if existing_passport['version'] == 'v1':
        password_received = crypto_utils.sha256(request.current_password)
        if password_received != existing_passport['password']:
            is_match = False
    else:
        is_match = bcrypt.checkpw(request.current_password.encode(), existing_passport['password'].encode())

    if not is_match:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_PASSWORD_INCORRECT_IN_RESET)

    if bcrypt.checkpw(request.new_password.encode(), old_password.encode()):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_SAME_NEW_PASSWORD)

    new_password = crypto_utils.hash_bcrypt(request.new_password)
    await core_service.update_one(Collections.PASSPORT, data_filter={'user_id': token_data['user_id']}, update={'$set': {'password': new_password, 'version': 'v2'}})
    # await core_service.delete_many(Collections.ACCESS_TOKENS, {'user_id': token_data['user_id']})

    return 'Password reset successful!'


async def refresh_access_token(token: str):
    """
    Refreshes the access token for a user.

    Args:
        token (str): The JWT refresh token.

    Raises:
        HTTPException: If the token is invalid or does not exist in the database.

    Returns:
        dict: A dictionary containing the new access token and its expiry time.
    """
    refresh_token_payload = token_util.verify_jwt_token(token, remove_reserved_claims=True)
    if refresh_token_payload['token_type'] != TokenType.REFRESH:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_REFRESH_TOKEN_INVALID)
    existing_refresh_token = await core_service.read_one(Collections.ACCESS_TOKENS, data_filter={'user_id': refresh_token_payload['user_id'], 'refresh_token': token})
    if not existing_refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_REFRESH_TOKEN_INVALID)
    access_token, access_token_expiry = token_util.create_jwt_token(refresh_token_payload, timedelta(minutes=config.ACCESS_TOKEN_VALIDITY))
    del refresh_token_payload['token_type']
    refresh_token, refresh_token_expires = token_util.create_jwt_token(refresh_token_payload, timedelta(minutes=config.REFRESH_TOKEN_VALIDITY), token_type=enums.TokenType.REFRESH)

    await core_service.update_one(
        Collections.ACCESS_TOKENS,
        data_filter={'_id': existing_refresh_token['_id']},
        update={'$set': {'access_token': access_token, 'access_token_expires': access_token_expiry, 'refresh_token': refresh_token, 'refresh_token_expires': refresh_token_expires}},
    )
    return {'access_token': access_token, 'access_token_expiry': access_token_expiry, 'refresh_token': refresh_token, 'refresh_token_expiry': refresh_token_expires}


async def send_signup_event_message(existing_user: dict[str, Any]):
    signup_data = {
        'event_type': enums.Event.SIGN_UP.value,
        'event_id': str(uuid.uuid4()),
        'created_at': date_utils.get_current_timestamp(),
        'event_data': [{'email_id': existing_user['email'], 'phone': existing_user['phone'], 'user_type': existing_user['user_type'], 'created_at': existing_user['created_at']}],
    }
    await servicebus.send_event_to_bus([signup_data])


async def get_app_component_permissions(user_id: str):
    """
    Returns app component permissions as a dictionary
    """
    permissions_dict = {}

    # Check if the user exists and retrieve their roles
    user = await check_user(user_id)
    app_role_ids = user.get('app_roles', [])
    if not app_role_ids:
        return permissions_dict

    # Aggregation pipeline to match roles and fetch permissions
    aggregation_pipeline: list[dict[str, Any]] = [
        {'$match': {'app_role_id': {'$in': app_role_ids}}},
        {
            '$lookup': {
                'from': Collections.PERMISSIONS,
                'let': {'type': enums.PermissionType.UI2.value, 'permission_id': '$permission_id'},
                'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$type', '$$type']}, {'$eq': ['$_id', '$$permission_id']}]}}}],
                'as': 'permissions',
            }
        },
        {'$unwind': {'path': '$permissions', 'preserveNullAndEmptyArrays': False}},
        {'$replaceRoot': {'newRoot': '$permissions'}},
        {'$project': {'permission': 1, 'resource': 1, 'section': 1, 'parent_permission_path': 1}},
    ]

    # Query user role permissions
    user_permissions = await core_service.query_read_all(Collections.APP_ROLES_PERMISSIONS, aggregate=aggregation_pipeline)

    # Function to set values in a nested dictionary
    def add_permission(node, permission_name, parent_path):
        if parent_path is None:
            node[permission_name] = True
            return
        parent_keys = parent_path.split('.')

        for key in parent_keys:
            if key not in node:
                node[key] = {}
            node = node[key]

        node[permission_name] = True

    # Build nested dictionary structure
    nested_permissions = defaultdict(dict)
    for perm in user_permissions:
        permission = perm['permission']
        parent_permission_path = perm['parent_permission_path']
        add_permission(nested_permissions, permission, parent_permission_path)

    return nested_permissions
