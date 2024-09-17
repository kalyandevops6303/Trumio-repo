from fastapi import HTTPException, Request, status

from app.server.config import config
from app.server.static import localization
from app.server.vendor.client import redis_client


def get_client_ip(request: Request):
    forwarded = request.headers.get('X-Forwarded-For')
    ip_address = forwarded.split(',')[0] if forwarded else request.client.host
    identifier = f"{ip_address}:{request.scope['method']}:{request.scope['path']}"
    return identifier


async def rate_limiter(key, limit):
    req = await redis_client.incr(key)
    if req == 1:
        await redis_client.expire(key, config.WINDOW_SIZE_OF_MAX_REQUEST)
    else:
        await redis_client.ttl(key)
    if req > limit:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=localization.EXCEPTION_RATE_LIMIT_EXCEEDED)


class RateLimiting:
    """
    A class used to manage Rate Limit the Api.
    """

    def __init__(self):
        """
        The JWTAuthUser constructor.

        Args:
            access_levels (list): List of access levels required by the user.
            token_type (TokenType): Expected token type (defaults to TokenType.BEARER).
        """

    async def __call__(self, request: Request = None):
        """
        Callable method to verify the authorization token and check the
        user's access levels.

        Args:
            credentials (HTTPAuthorizationCredentials, optional): HTTP authorization
                credentials obtained from the HTTP Bearer token.

        Raises:
            HTTPException: If the token is invalid, user does not exist,
                account is not active, or access level is insufficient.

        Returns:
            dict: The verified token data.
        """
        # Extract the token from the credentials
        host = get_client_ip(request)
        await rate_limiter(host, config.MAX_REQUEST_ALLOWED)

        return None
