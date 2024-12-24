from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Path, Response, status
from fastapi.exceptions import HTTPException

from app.server.middlewares.headers import get_user_agent
from app.server.models.user_tokens import UserTokensCreateSocialRequest
from app.server.services.social_auth import oauth_handler
from app.server.static import localization
from app.server.static.enums import OAuthType

router = APIRouter()


@router.post('/user/social-auth/{provider}', summary='Sign up / Sign in with social provider')
async def social_auth(
    provider: Annotated[OAuthType, Path()], token_payload: Annotated[UserTokensCreateSocialRequest, Body()], response: Response, user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]
):
    """
    A function that handles social authentication / authorization for a given provider.

    ### Args:
    - **provider**: The OAuthType provider.
    - **token_payload**: The token payload.
    ### Raises:
    - **HTTPException**: status.HTTP_400_BAD_REQUEST, if the provider is invalid.
    ### Returns:
    - A dictionary containing the status and data.
    """

    # Only google is allowed.
    if not provider.GOOGLE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_PROVIDER)

    # Token is created and stored in database
    data = await oauth_handler(id_token_raw=token_payload.id_token, user_type=token_payload.user_type, response=response, user_agent=user_agent)

    return {'status': 'SUCCESS', 'data': data}
