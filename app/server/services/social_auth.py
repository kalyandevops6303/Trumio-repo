from typing import Any

from fastapi import HTTPException, status
from google.auth.transport import requests
from google.oauth2 import id_token

import app.server.database.core_data as core_service
from app.server.config.config import CLIENT_ID
from app.server.models.user_tokens import UserTokensCreateDB
from app.server.models.users import UserCreateDB, UserOAuthCreateRequest
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.static.enums import OAuthType


def verify_token(token: str):
    """
    Verify a given token using Google's OAuth 2.0 protocol.

    Args:
        token (str): The token to be verified.
    Returns:
        The result of the token verification.
    """
    return id_token.verify_oauth2_token(token, requests.Request(), CLIENT_ID)


async def oauth_handler(payload: UserOAuthCreateRequest, user_type: str) -> dict[str, Any]:
    """
    Handle social authorization for user.

    Args:
        payload (UserOAuthCreateRequest): A dictionary containing user information like id_token, access_token, and refresh_token.
        user_type (str): A string representing the type of user attempting to sign in.
    Returns:
        dict: A dictionary containing the access_token and refresh_token of the user.
    """
    # Is always present in the payload
    # ----------
    id_token_raw = payload['id_token']
    access_token = payload['access_token']
    # ----------
    # Refresh token is only present for the first time when a user logs in
    refresh_token = payload.get('refresh_token', '')
    # Final payload to return
    response = {'access_token': access_token, 'refresh_token': refresh_token}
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
            # Creating a new user
            if not existing_user:
                user_data_dict = await create_ouath_user_data(email=email, oauth_type=OAuthType.GOOGLE.value, email_verified=email_verified, user_type=user_type)
                await core_service.create_one(collection_name=Collections.USERS, data=user_data_dict)
            # Creating a new access token with a refresh token
            if refresh_token:
                current_user = await core_service.read_one(Collections.USERS, data_filter={'email': email})
                # NOTE: Expiry for both tokens is set to 0
                token_token_dict = await create_ouath_token_data(user_id=current_user['_id'], access_token=access_token, refresh_token=refresh_token, access_token_expires=0, refresh_token_expires=0)
                await core_service.create_one(Collections.ACCESS_TOKENS, token_token_dict)

    return response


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
    user_data_dict = user_data.dict(exclude=None)

    return user_data_dict


async def create_ouath_token_data(user_id: str, access_token: str, refresh_token: str, access_token_expires: int, refresh_token_expires: int) -> dict[str, Any]:
    """
    Creates an OAuth token data dictionary.

    Args:
        user_id (str): A string representing the user ID.
        access_token (str): A string representing the access token.
        refresh_token (str): A string representing the refresh token.
        access_token_expires (int): An integer representing the time in seconds when the access token expires.
        refresh_token_expires (int): An integer representing the time in seconds when the refresh token expires.
    Returns:
        dict: A dictionary containing the user ID, access token, refresh token, access token expiry time, and refresh token expiry time.
    """
    token_data = {'user_id': user_id, 'access_token': access_token, 'refresh_token': refresh_token, 'access_token_expires': access_token_expires, 'refresh_token_expires': refresh_token_expires}
    token_data = UserTokensCreateDB(**token_data)
    token_data_dict = token_data.dict(exclude=None)

    return token_data_dict
