from typing import Any, Optional

from fastapi import HTTPException, status
from google.auth.transport import requests
from google.oauth2 import id_token

import app.server.database.core_data as core_service
from app.server.config import config
from app.server.models.users import UserCreateDB
from app.server.services.auth_manager import create_tokens
from app.server.static import enums, localization
from app.server.static.collections import Collections


def verify_token(token: str):
    """
    Verify a given token using Google's OAuth 2.0 protocol.

    Args:
        token: The token to be verified.
    Returns:
        The result of the token verification.
    """

    return id_token.verify_oauth2_token(token, requests.Request(), config.CLIENT_ID)


async def oauth_handler(id_token_raw: str, user_type: Optional[enums.Role], user_agent: dict[str, Any]) -> dict[str, Any]:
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
    full_name = id_token_verified_dict.get('name', None)
    first_name = id_token_verified_dict.get('given_name', None)
    last_name = id_token_verified_dict.get('family_name', None)
    picture = id_token_verified_dict.get('picture', None)

    # Create a new user in database using transactions.
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': email})

            # Creating a new user.
            if not existing_user:
                if user_type is None:
                    raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, localization.EXCEPTION_SELECT_USER_TYPE)
                user_data_dict = await create_ouath_user_data(email=email, oauth_type=enums.OAuthType.GOOGLE.value, email_verified=email_verified, user_type=user_type.value)
                existing_user = await core_service.create_one(collection_name=Collections.USERS, data=user_data_dict)

            # Check if the user is signed up via google auth.
            if existing_user['oauth_type'] != 'google':
                raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_DIFFERENT_PROVIDER)

            # Creating a new access token with a refresh token.
            token_data_response = await create_tokens(user_id=existing_user['_id'], user_type=existing_user['user_type'], user_agent=user_agent)

            # Attaching the checkpoint for user's progress to complete the onboarding.
            token_data_response['checkpoint'] = existing_user['checkpoint']

            # Adding additional details to the payload if they are available from google.
            token_data_response['full_name'] = full_name
            token_data_response['first_name'] = first_name
            token_data_response['last_name'] = last_name
            token_data_response['picture'] = picture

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

    user_data = {'email': email, 'oauth_type': oauth_type, 'email_verified': email_verified, 'user_type': user_type, 'checkpoint': enums.Checkpoint.MOBILE_VERIFICATION.value}
    user_data = UserCreateDB(**user_data)
    return user_data.dict(exclude=None)
