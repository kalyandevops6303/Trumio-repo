# pylint: skip-file

from typing import Any, Optional

from fastapi import HTTPException, Response, status
from google.auth.transport import requests
from google.oauth2 import id_token

import app.server.database.core_data as core_service
import app.server.services.comet_chat as comet_chat_service
from app.server.config import config
from app.server.models.client_info import ClientInfoCreateDB
from app.server.models.talent_info import TalentInfoCreateDB
from app.server.models.users import UserCreateDB
from app.server.services.auth_manager import create_tokens
from app.server.services.validations import verify_flextern_talent
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.static.enums import AccountStatus


def verify_token(token: str):
    """
    Verify a given token using Google's OAuth 2.0 protocol.

    Args:
        token: The token to be verified.
    Returns:
        The result of the token verification.
    """

    return id_token.verify_oauth2_token(token, requests.Request(), config.GOOGLE_CLIENT_ID)


async def oauth_handler(id_token_raw: str, user_type: Optional[enums.Role], response: Response, user_agent: dict[str, Any]) -> dict[str, Any]:
    """
    Handles OAuth authentication by verifying an ID token, processing its details,
    creating a new user in the database if necessary, and creating a new access token
    with a refresh token. Returns a dictionary containing the token data.

    Args:
        id_token_raw: A string representing the ID token.
        user_type: A Role enum representing the user's role.
    Returns:
        A dictionary containing the token data.
    """

    try:
        id_token_verified_dict = verify_token(id_token_raw)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=localization.EXCEPTION_TOKEN_VERIFY_FAILED) from exc

    # Processed details from id_token hash data.
    email = id_token_verified_dict['email']
    email_verified = id_token_verified_dict['email_verified']

    # Create a new user in database using transactions.
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': email})
            user_type = existing_user.get('user_type') or user_type
            token_type = enums.TokenType.BEARER
            # Creating a new user.
            if not existing_user:
                if user_type is None:
                    raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, localization.EXCEPTION_SELECT_USER_TYPE)

                profile_data = {}
                profile_db = ''
                full_name = id_token_verified_dict.get('name', '')
                first_name = id_token_verified_dict.get('given_name', '')
                last_name = id_token_verified_dict.get('family_name', '')
                picture = id_token_verified_dict.get('picture', '')
                email = id_token_verified_dict.get('email', '')
                token_type = enums.TokenType.SIGN_UP
                user_data_dict = await create_ouath_user_data(email=email, oauth_type=enums.OAuthType.GOOGLE.value, email_verified=email_verified, user_type=user_type.value)
                existing_user = await core_service.create_one(collection_name=Collections.USERS, data=user_data_dict, session=session)

                if await verify_flextern_talent(existing_user):
                    await core_service.update_many(
                        collection_name=Collections.FLEXTERN_INVITATION,
                        data_filter={'invitee.user_id': email},
                        update={'$set': {'invitee.user_id': existing_user['_id'], 'user_status': enums.UserStatus.REGISTERED.value}},
                        session=session,
                    )

                # This will update all the invitations sent to the user in the database from email to user_id.
                await core_service.update_many(
                    collection_name=Collections.REQUESTS,
                    data_filter={'request_to.email_id': email},
                    update={'$set': {'request_to.user_id': existing_user['_id'], 'user_status': enums.UserStatus.REGISTERED.value}},
                    session=session,
                )

                # Checking if the first and last names are present.
                if first_name == '' and last_name == '':
                    full_name_list = full_name.split()
                    if len(full_name_list) > 1:
                        first_name = full_name_list[0]
                        last_name = full_name_list[1]
                    else:
                        first_name = full_name

                # Update the respective collection according to selected user type.
                if user_type == enums.Role.CLIENT.value:
                    profile_data = ClientInfoCreateDB(user_id=existing_user['_id'], first_name=first_name, last_name=last_name, image_uri=picture)
                    profile_db = Collections.CLIENT_INFO
                elif user_type == enums.Role.TALENT.value:
                    profile_data = TalentInfoCreateDB(user_id=existing_user['_id'], first_name=first_name, last_name=last_name, image_uri=picture)
                    profile_db = Collections.TALENT_INFO

                await core_service.create_one(collection_name=profile_db, data=profile_data, session=session)

            elif existing_user['checkpoint'] == enums.Checkpoint.MOBILE_VERIFICATION.value:
                token_type = enums.TokenType.SIGN_UP

            # Check if the user is signed up via google auth.
            if existing_user.get('oauth_type') and existing_user.get('oauth_type') != 'google':
                raise HTTPException(status.HTTP_403_FORBIDDEN, detail='This Google ID is registered using password. Use a different email to sign up!')

    existing_user = await core_service.read_one(Collections.USERS, {'_id': existing_user['_id']})
    # Creating a new access token with a refresh token.
    token_data_response = await create_tokens(user_id=existing_user['_id'], user_type=existing_user['user_type'], token_type=token_type, user_agent=user_agent)
    chat_response = await comet_chat_service.create_user({'user_id': existing_user['_id'], 'user_type': existing_user['user_type']})
    if not chat_response.get('error'):
        token_data_response['comet_chat_token'] = chat_response['data']['authToken']
    # Attaching the checkpoint for user's progress to complete the onboarding.
    token_data_response['checkpoint'] = existing_user['checkpoint']
    token_data_response['is_flextern'] = True if await verify_flextern_talent(existing_user) else False
    response.set_cookie(key='access_token', value=token_data_response['access_token'], httponly=True, max_age=config.ACCESS_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    response.set_cookie(key='refresh_token', value=token_data_response['refresh_token'], httponly=True, max_age=config.REFRESH_TOKEN_VALIDITY * 60, secure=True, samesite='None')
    del token_data_response['access_token']
    del token_data_response['refresh_token']
    return token_data_response


async def create_ouath_user_data(email: str, oauth_type: str, email_verified: bool, user_type: str) -> dict[str, Any]:
    """
    Creates an OAuth user data dictionary.

    Args:
        email: A string representing the user's email address.
        oauth_type: A string representing the type of OAuth authentication the user has used.
        email_verified: A boolean representing whether the user's email has been verified.
        user_type: A string representing the type of user.
    Returns:
        A dictionary containing the user's email, oauth_type, email_verified, and user_type.
    """

    user_data = {
        'email': email,
        'oauth_type': oauth_type,
        'email_verified': email_verified,
        'user_type': user_type,
        'checkpoint': enums.Checkpoint.MOBILE_VERIFICATION.value,
        'account_status': AccountStatus.SIGN_UP,
    }
    user_data = UserCreateDB(**user_data)
    return user_data.model_dump(exclude=None)
