from typing import Any

from fastapi import HTTPException, status
from google.auth.transport import requests
from google.oauth2 import id_token

import app.server.database.core_data as core_service
from app.server.config.config import CLIENT_ID
from app.server.models.users import UserCreateDB
from app.server.services.auth_manager import create_tokens
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.static.enums import OAuthType, Role


def verify_token(token: str):
    """
    Verify a given token using Google's OAuth 2.0 protocol.

    Args:
        token (str): The token to be verified.
    Returns:
        The result of the token verification.
    """
    return id_token.verify_oauth2_token(token, requests.Request(), CLIENT_ID)


async def oauth_handler(id_token_raw: str, user_type: Role, user_agent: dict[str, Any]) -> dict[str, Any]:
    """
    Handles OAuth authentication by verifying an ID token, processing its details,
    creating a new user in the database if necessary, and creating a new access token
    with a refresh token. Returns a dictionary containing the token data.

    Args:
        id_token_raw (str): A string representing the ID token.
        user_type (Role): A Role enum representing the user's role.

    Returns:
        dict[str, Any]: A dictionary containing the token data.
    """
    try:
        id_token_verified_dict = verify_token(id_token_raw)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_ID_TOKEN_INVALID) from exc
    # Processed details from id_token hash data
    # ----------
    email = id_token_verified_dict['email']
    email_verified = id_token_verified_dict['email_verified']
    # ----------
    # Create a new user in database using transactions
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': email})
            # TODO: Check if user already exists with the credentials other than google auth
            # Creating a new user
            if not existing_user:
                user_data_dict = await create_ouath_user_data(email=email, oauth_type=OAuthType.GOOGLE.value, email_verified=email_verified, user_type=user_type.value)
                await core_service.create_one(collection_name=Collections.USERS, data=user_data_dict)
            # Check if the user is signed up via google auth
            if existing_user['oauth_type'] != 'google':
                raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_DIFFERENT_PROVIDER)
            # Creating a new access token with a refresh token
            current_user = await core_service.read_one(Collections.USERS, data_filter={'email': email})
            token_data_response = await create_tokens(user_id=current_user['_id'], user_type=user_type, user_agent=user_agent)
            # Attaching the checkpoint for user's progress to complete the onboarding.
            token_data_response.update({'checkpoint': current_user['checkpoint']})

    return token_data_response


async def create_ouath_user_data(email: str, oauth_type: str, email_verified: bool, user_type: str) -> dict[str, Any]:
    """
    Creates an OAuth user data dictionary.

    Args:
        email (str): A string representing the user's email address.
        oauth_type (str): A string representing the type of OAuth authentication the user has used.
        email_verified (bool): A boolean representing whether the user's email has been verified.
        user_type (str): A string representing the type of user.
    Returns:
        dict: A dictionary containing the user's email, oauth_type, email_verified, and user_type.
    """
    user_data = {'email': email, 'oauth_type': oauth_type, 'email_verified': email_verified, 'user_type': user_type}
    user_data = UserCreateDB(**user_data)
    return user_data.dict(exclude=None)
