from typing import Annotated

import requests
from fastapi import APIRouter, Path, Query, status
from fastapi.exceptions import HTTPException
from fastapi.responses import RedirectResponse

from app.server.config.config import CLIENT_ID, CLIENT_SECRET
from app.server.services.social_auth import oauth_handler
from app.server.static import localization
from app.server.static.constants import AUTH_URL, REDIRECT_URI, TOKEN_URL
from app.server.static.enums import OAuthType, Role

router = APIRouter()


# TODO: Need to change the api route name to "/social_auth/validate"
@router.get('/callback')
async def callback(code: Annotated[str, Query()]):
    """
    Retrieves the ID token by exchanging the authorization code and returns the corresponding data.

    Args:
        code (str): The authorization code obtained from the redirect URI.
    Returns:
        dict: A dictionary containing the HTTP status code and the data.
            - The status code is an integer value of 200 which represents the OK status.
            - The data is a dictionary object containing the ID token and its related information.
    """
    # Exchange authorization code for ID token
    client_credentials = {'code': code, 'client_id': CLIENT_ID, 'client_secret': CLIENT_SECRET, 'redirect_uri': REDIRECT_URI, 'grant_type': 'authorization_code'}
    response_object = requests.post(TOKEN_URL, data=client_credentials)
    response_dict = response_object.json()
    # TODO: Need to refactor according to user_type. For now its just "TALENT"
    data = await oauth_handler(response_dict, user_type=Role.TALENT.value)

    return {'status': status.HTTP_200_OK, 'data': data}


@router.get('/social_auth/{provider}')
async def social_auth(provider: Annotated[OAuthType, Path()]):
    """
    Retrieves the user's authentication information
    from the specified social media provider.

    Args:
        provider (Annotated[OAuthType, Path()]): The social media platform provider being used for authentication.
    Returns:
        RedirectResponse: A redirect response to the authentication URL for the specified provider.
    Raises:
        HTTPException: An exception is raised if the specified provider is not supported.
    """
    if not provider.GOOGLE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_PROVIDER)

    params = {'client_id': CLIENT_ID, 'redirect_uri': REDIRECT_URI, 'response_type': 'code', 'scope': 'openid email profile'}
    redirect_url = AUTH_URL + '?' + '&'.join([f'{key}={value}' for key, value in params.items()])

    return RedirectResponse(url=redirect_url)
