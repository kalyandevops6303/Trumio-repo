from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Request, Response

from app.response_schemas import forget_password, permissions, signin, signup
from app.server.middlewares.headers import get_user_agent
from app.server.models.auth import DelegateSignupCreateRequest, EmailLoginRequest, ForgotPasswordChangeRequest, ForgotPasswordCreateRequest, ForgotPasswordVerifyRequest
from app.server.models.otp_models import PhoneOtpCreateRequest, PhoneOtpVerifyRequest
from app.server.models.passport import PassportCreateRequest
from app.server.models.users import EmailCreateRequest, EmailVerifyRequest, ResetPasswordRequest
from app.server.services import auth_manager
from app.server.static import enums
from app.server.utils.rate_limiting_util import RateLimiting
from app.server.utils.token_util import JWTAuthUser

sign_up_router = APIRouter()
sign_in_router = APIRouter()
forgot_password_router = APIRouter()
permissions_router = APIRouter()


@sign_up_router.post(
    '/flextern/email/check', summary='Email verification for flextern invited talent/client', responses=signup.json_response_schemas['signup_flextern_email_check_response_schema.json']
)
async def verify_email(request: Annotated[EmailCreateRequest, Body()], invitation_token: str, response: Response, user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]) -> dict[str, Any]:
    """
    Email verification for flextern invited talent

    ### Args:
    - **request**: The request object which contains the data required to verify.
    ### Returns:
    - A dictionary with the status and data of the response.
    """

    data = await auth_manager.verify_email_handler(request, invitation_token, response, user_agent)

    return {'status': 'SUCCESS', 'data': data}


@sign_up_router.post('/user/email/create-otp', summary='Creates a new OTP for email verification', deprecated=True)
async def create_email_otp(request: Annotated[EmailCreateRequest, Body()]) -> dict[str, Any]:
    """
    Creates a new OTP for email verification.

    ### Args:
    - **request**: The request object which contains the data required to create an OTP.
    ### Returns:
    - A dictionary with the status and data of the response.
    """

    data = await auth_manager.create_email_otp_handler(request)

    return {'status': 'SUCCESS', 'data': data}


@sign_up_router.post('/user/email/verify-otp', summary='Verifies an OTP for email verification and creates a user in database', deprecated=True)
async def verify_email_otp(request: Annotated[EmailVerifyRequest, Body()], response: Response, user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]) -> dict[str, Any]:
    """
    Verifies an OTP for email verification and creates a user in database.

    ### Args:
    - **request**: The request payload containing email and OTP.
    - **user_agent**: The user agent information of the request.
    ### Returns:
    - A dictionary containing the status code and the data returned after verifying the OTP.
    """

    data = await auth_manager.verify_email_otp_handler(request, response, user_agent)

    return {'status': 'SUCCESS', 'data': data}


@sign_up_router.post('/user/password/create', summary='Creates a new password for a user', responses=signup.json_response_schemas['signup_password_create_response_schema.json'])
async def create_new_password(
    request: Annotated[PassportCreateRequest, Body()], token=Depends(JWTAuthUser(access_levels=[enums.Role.TALENT, enums.Role.CLIENT], token_type=enums.TokenType.SIGN_UP))
) -> dict[str, Any]:
    """
    Creates a password for a new user.

    ### Args:
    - **request**: Request object of type PassportCreateRequest.
    - **token**: Token object annotated with the roles of Talent and Client.
    ### Returns:
    - A dictionary containing a status code of 200 and a data object.
    """

    data = await auth_manager.create_new_password_handler(request, token)

    return {'status': 'SUCCESS', 'data': data}


@sign_up_router.post('/user/phone/create-otp', summary='Creates a new OTP for phone verification', responses=signup.json_response_schemas['signup_flextern_phone_create-otp_response_schema.json'])
async def create_phone_otp(
    request_data: Annotated[PhoneOtpCreateRequest, Body()], request: Request, token=Depends(JWTAuthUser(access_levels=[enums.Role.TALENT, enums.Role.CLIENT], token_type=enums.TokenType.SIGN_UP))
) -> dict[str, Any]:
    """
    Creates a new OTP for phone verification.

    ### Args:
    - **request**: The request object containing the phone number for which OTP is to be generated.
    - **token**: The JWT token for authentication.
    ### Returns:
    - A dictionary containing the status and data.
    """
    rate_limiting = RateLimiting(user_id=token['user_id'], request=request)
    await rate_limiting.verify_rate_limit()
    data = await auth_manager.create_phone_otp_handler(request_data, token)

    return {'status': 'SUCCESS', 'data': data}


@sign_up_router.post('/user/phone/verify-otp', summary='Verifies an OTP for phone verification', responses=signup.json_response_schemas['signup_flextern_phone_verify-otp_response_schema.json'])
async def verify_phone_otp(
    request_data: Annotated[PhoneOtpVerifyRequest, Body()], request: Request, token=Depends(JWTAuthUser(access_levels=[enums.Role.TALENT, enums.Role.CLIENT], token_type=enums.TokenType.SIGN_UP))
) -> dict[str, Any]:
    """
    Verifies an OTP for phone verification.

    ### Args:
    - **request**: The request object containing the phone OTP verification data.
    - **token**: The JWT token used for authentication and authorization.
    ### Returns:
    - A dictionary containing the status and data for the phone OTP verification.
    """
    rate_limiting = RateLimiting(user_id=token['user_id'], request=request)
    await rate_limiting.verify_rate_limit()
    data = await auth_manager.verify_phone_otp_handler(request_data, token)

    return {'status': 'SUCCESS', 'data': data}


@sign_up_router.post('/user/delegate/signup', summary='Signs up a client delegate through email and password', deprecated=True)
async def delegate_sign_up(
    request: Annotated[DelegateSignupCreateRequest, Body()], _invitation_token: str, response: Response, user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]
) -> dict[str, Any]:
    """
    Signs up a client delegate through email and password

    ### Args:
    - **request**: The request object containing email and password of delegate.
    - **__invitation_token**: The JWT token used for validating expiry of the signup invitation
    ### Returns:
    - A dictionary containing the status and data for the phone OTP verification.
    """

    data = await auth_manager.delegate_sign_up(request, _invitation_token, response, user_agent)

    return {'status': 'SUCCESS', 'data': data}


@sign_in_router.post('/user/sign-in', summary='Signs in a user using email and password', responses=signin.json_response_schemas['user_signin_response_schemas.json'])
async def sign_in(params: Annotated[EmailLoginRequest, Body()], user_agent: Annotated[dict[str, Any], Depends(get_user_agent)], response: Response) -> dict[str, Any]:
    """
    This function handles the sign-in request for users with email and password.

    ### Args:
    - **params**: An instance of EmailLoginRequest class containing the email and password of the user attempting to sign in.
    - **user_agent**: A dictionary object containing the user agent information of the client making the request.
    ### Returns:
    - A dictionary object with status code and user access token.
    """

    data = await auth_manager.sign_in_handler(params, user_agent, response)

    return {'status': 'SUCCESS', 'data': data}


@sign_in_router.post('/user/logout', summary='Logs out a user', responses=signin.json_response_schemas['user_logout_response_schemas.json'])
async def logout(response: Response, token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    This function handles the logout all sessions of a user

    ### Args:
    - **token_data**: The JWT token data of the user attempting to logout.
    ### Returns:
    - A dictionary object with status code and user access token.
    """

    data = await auth_manager.logout_handler(token, response)

    return {'status': 'SUCCESS', 'data': data}


@sign_in_router.post('/auth/refresh', summary='Creates new access token for session maintenance', deprecated=True)
async def refresh_access_token(refresh_token: str = Body(..., embed=True)) -> dict[str, Any]:
    data = await auth_manager.refresh_access_token(refresh_token)
    return {'data': data, 'status': 'SUCCESS'}


@forgot_password_router.post(
    '/user/forgot-password/create', summary='Creates a forgot password request for a user using an OTP', responses=forget_password.json_response_schemas['forgot_password_create_response_schemas.json']
)
async def forgot_password_create(request: Annotated[ForgotPasswordCreateRequest, Body()], ratelimit_request: Request) -> dict[str, Any]:
    """
    Creates a forgot password request for a user and returns a dictionary
    containing the status and data of the request.

    ### Args:
    - **request**: The request object containing the necessary information for the forgot password request.
    ### Returns:
    - A dictionary containing the status and data of the forgot password request.
    """
    rate_limiting = RateLimiting(user_id='', request=ratelimit_request, email=request.email)
    await rate_limiting.verify_rate_limit()
    data = await auth_manager.fp_creation_handler(request)

    return {'status': 'SUCCESS', 'data': data}


@forgot_password_router.post(
    '/user/forgot-password/verify', summary='Verifies a forgot password request using an OTP', responses=forget_password.json_response_schemas['forgot_password_verify_response_schemas.json']
)
async def forgot_password_verify(
    request: Annotated[ForgotPasswordVerifyRequest, Body()], ratelimit_request: Request, response: Response, user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]
) -> dict[str, Any]:
    """
    Perform a POST request to verify email via OTP.

    ### Args:
    - **request**: The request payload containing the user's email and verification code.
    - **user_agent**: The user agent header.
    ### Returns:
    - A dictionary containing the status code and the response data.
    """
    rate_limiting = RateLimiting(user_id='', request=ratelimit_request, email=request.email)
    await rate_limiting.verify_rate_limit()

    data = await auth_manager.fp_verification_handler(request, response, user_agent)

    return {'status': 'SUCCESS', 'data': data}


@forgot_password_router.post('/user/forgot-password/change', summary='Changes the password of a user', responses=forget_password.json_response_schemas['forgot_password_change_response_schemas.json'])
async def forgot_password_change(
    request: Annotated[ForgotPasswordChangeRequest, Body()], token_data=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT], enums.TokenType.RESET_PASSWORD))
) -> dict[str, Any]:
    """
    Handles the POST request to change the password of a user.

    ### Args:
    - **request**: Annotated instance representing the request body.
    ### Returns:
    - A dictionary containing the updated status and data (if any).
    """

    data = await auth_manager.fp_change_handler(request, token_data)

    return {'status': 'SUCCESS', 'data': data}


@forgot_password_router.post('/user/reset-password', summary="Resets the user's password", deprecated=True)
async def reset_password(request: Annotated[ResetPasswordRequest, Body()], ratelimit_request: Request, token_data=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Handles the POST request to reset the user's password.

    ### Args:
    - **request**: Annotated instance representing the request body.
    ### Returns:
    - A dictionary containing the updated status and data (if any).
    """
    rate_limiting = RateLimiting(user_id=token_data['user_id'], request=ratelimit_request)
    await rate_limiting.verify_rate_limit()

    data = await auth_manager.reset_password(request, token_data)

    return {'status': 'SUCCESS', 'data': data}


@permissions_router.get(
    '/app-component-permissions', summary='Get app component permissions for app role', responses=permissions.json_response_schemas['app-component-permissions_response_schema.json']
)
async def get_app_component_permissions(token_data=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get app component permissions for app role

    ### Args:
    - **token**: The JWT token used for authentication and authorization.
    ### Returns:
    - A dictionary containing the user permissions
    """

    data = await auth_manager.get_app_component_permissions(token_data['user_id'])

    return {'status': 'SUCCESS', 'data': data}


@permissions_router.post('/permission-labels', summary='Get permission labels')
async def get_permission_labels(token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get permission labels for an app role

    ### Args:
    - **token**: The JWT token used for authentication and authorization.
    ### Returns:
    - A dictionary containing the permission labels
    """

    data = await auth_manager.get_permission_labels(token['user_id'])
    return {'status': 'SUCCESS', 'data': data}


@sign_in_router.post('/admin/sign-in', summary='Signs in a user using email and password')
async def admin_sign_in(params: Annotated[EmailLoginRequest, Body()], user_agent: Annotated[dict[str, Any], Depends(get_user_agent)], response: Response) -> dict[str, Any]:
    """
    This function handles the sign-in request for admin with email and password.

    ### Args:
    - **params**: An instance of EmailLoginRequest class containing the email and password of the user attempting to sign in.
    - **user_agent**: A dictionary object containing the user agent information of the client making the request.
    ### Returns:
    - A dictionary object with status code and user access token.
    """

    data = await auth_manager.admin_sign_in_handler(params, user_agent, response)

    return {'status': 'SUCCESS', 'data': data}
