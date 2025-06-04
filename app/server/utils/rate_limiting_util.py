from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, Request, status

from app.server.config import config
from app.server.logger.custom_logger import logger
from app.server.static import localization
from app.server.vendor.client import redis_client

# def get_client_ip(request: Request):
#     forwarded = request.headers.get('X-Forwarded-For')
#     ip_address = forwarded.split(',')[0] if forwarded else request.client.host
#     identifier = f"{ip_address}:{request.scope['method']}:{request.scope['path']}"
#     return identifier


def get_identifier(user_id: str, request: Request, email: Optional[str] = ''):
    if email:
        identifier = f"{email}:{request.scope['method']}:{request.scope['path']}"
    else:
        identifier = f"{user_id}:{request.scope['method']}:{request.scope['path']}"
    return identifier


def get_daily_identifier(user_id: str):
    """Create a daily-based identifier for resume API"""
    today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    identifier = f'{user_id}:resume:{today}'
    return identifier


async def rate_limiter(key, limit, time_delta=None):
    try:
        req = redis_client.incrby(key, 1)
        redis_client.get(key)
        if req == 1:
            redis_client.expire(key, time=time_delta if time_delta else timedelta(seconds=config.WINDOW_SIZE_OF_MAX_REQUEST))
        elif req > limit:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=localization.EXCEPTION_RATE_LIMIT_EXCEEDED)
    except Exception as error:  # pylint: disable=broad-except
        logger.error(f'Error >>>>>>>>>>: {error}')
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=localization.EXCEPTION_RATE_LIMIT_EXCEEDED) from error
    finally:
        redis_client.close()


async def daily_resume_rate_limiter(key: str, limit: int = 5):
    """Rate limiter specific to resume API with daily reset"""
    try:
        req = redis_client.incrby(key, 1)
        if req == 1:
            redis_client.expire(key, time=timedelta(days=1))
        elif req > limit:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=localization.EXCEPTION_RATE_LIMIT_EXCEEDED)

    except Exception as error:
        logger.error(f'Resume Rate Limit Error: {error}')
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=localization.EXCEPTION_RATE_LIMIT_EXCEEDED) from error

    finally:
        redis_client.close()


class RateLimiting:
    """
    A class used to manage Rate Limit the Api.
    """

    def __init__(self, user_id: str, request: Request = None, email: Optional[str] = ''):
        """
        The JWTAuthUser constructor.

        Args:
            access_levels (list): List of access levels required by the user.
            token_type (TokenType): Expected token type (defaults to TokenType.BEARER).
        """
        self.user_id = user_id
        self.request = request
        self.email = email

    async def verify_rate_limit(self):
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
        host = get_identifier(self.user_id, self.request, self.email)
        logger.debug(f'Host: {host}')
        await rate_limiter(host, config.MAX_REQUEST_ALLOWED)

        return None

    async def verify_resume_rate_limit(self):
        host = get_daily_identifier(self.user_id)
        logger.debug(f'Host: {host}')
        await daily_resume_rate_limiter(host, config.MAX_REQUEST_ALLOWED_RESUME_PER_DAY)

        return None
