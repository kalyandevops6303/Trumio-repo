from typing import Annotated

from fastapi import APIRouter, Body, Path, status
from fastapi.exceptions import HTTPException

from app.server.models.user_tokens import UserTokensCreateSocialRequest
from app.server.services.social_auth import oauth_handler
from app.server.static import localization
from app.server.static.enums import OAuthType

router = APIRouter()


@router.post('/social-auth/{provider}')
async def social_auth(provider: Annotated[OAuthType, Path()], token_payload: Annotated[UserTokensCreateSocialRequest, Body()]):
    """
    A function that handles social authentication / authorization for a given provider.

    ### Args:
    - **provider** (Annotated[OAuthType, Path()]): The OAuthType provider.
    - **token_payload** (Annotated[UserTokensCreateSocialRequest, Body()]): The token payload.
    ### Raises:
    - **HTTPException**: status.HTTP_400_BAD_REQUEST, if the provider is invalid.
    ### Returns:
    - **dict**: A dictionary containing the status and data.
    """
    if not provider.GOOGLE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_PROVIDER)
    # Token is created and stored in database
    data = await oauth_handler(id_token_raw=token_payload.id_token, user_type=token_payload.user_type)

    return {'status': status.HTTP_200_OK, 'data': data}
