from typing import Annotated

import requests
from fastapi import APIRouter, Path, Query, status
from fastapi.exceptions import HTTPException
from fastapi.responses import RedirectResponse

from app.server.services.social_auth import verify_token
from app.server.static.constants import CLIENT_ID, CLIENT_SECRET, REDIRECT_URI
from app.server.static.enums import OAuthType

router = APIRouter()


@router.get('/callback')
async def callback(code: Annotated[str, Query()]):
    # Exchange authorization code for ID token
    token_url = 'https://oauth2.googleapis.com/token'
    data = {'code': code, 'client_id': CLIENT_ID, 'client_secret': CLIENT_SECRET, 'redirect_uri': REDIRECT_URI, 'grant_type': 'authorization_code'}
    response = requests.post(token_url, data=data)
    response_json = response.json()
    return response_json.get('id_token')


@router.get('/social_auth/{provider}')
async def social_auth(provider: Annotated[OAuthType, Path()]):
    if not provider.GOOGLE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid provider')

    auth_url = 'https://accounts.google.com/o/oauth2/auth'
    params = {'client_id': CLIENT_ID, 'redirect_uri': REDIRECT_URI, 'response_type': 'code', 'scope': 'openid email'}
    redirect_url = auth_url + '?' + '&'.join([f'{key}={value}' for key, value in params.items()])
    return RedirectResponse(url=redirect_url)


@router.post('/social_auth/verify/{provider}')
async def social_auth_verify(provider: Annotated[OAuthType, Path()], token: Annotated[str, Query()]):
    if not provider.GOOGLE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid provider')
    verified_details = verify_token(token)
    return verified_details
