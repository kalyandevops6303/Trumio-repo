from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, status

from app.server.middlewares.headers import get_user_agent
from app.server.models.auth import EmailLoginRequest, ForgotPasswordChangeRequest, ForgotPasswordCreateRequest, ForgotPasswordVerifyRequest
from app.server.models.otp_models import PhoneOtpCreateRequest, PhoneOtpVerifyRequest
from app.server.models.passport import PassportCreateRequest
from app.server.models.users import EmailCreateRequest, EmailVerifyRequest
from app.server.services import auth_manager
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()
sign_in_router = APIRouter()
forgot_password_router = APIRouter()


@router.post('/talent/email/create-otp', summary='Creates a new otp for email verification')
async def create_email_otp_talent(params: EmailCreateRequest) -> dict[str, Any]:
    data = await auth_manager.create_email_otp(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/talent/email/verify-otp', summary='Verifies an otp for email verification and creates a Talent type user')
async def verify_email_otp_talent(params: Annotated[EmailVerifyRequest, Body()], user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]) -> dict[str, Any]:
    data = await auth_manager.verify_email_otp(params, enums.Role.TALENT, user_agent)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/client/email/create-otp', summary='Creates a new otp for email verification')
async def create_email_otp_client(params: EmailCreateRequest) -> dict[str, Any]:
    data = await auth_manager.create_email_otp(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/client/email/verify-otp', summary='Verifies an otp for email verification and creates a Client type user')
async def verify_email_otp_client(params: Annotated[EmailVerifyRequest, Body()], user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]) -> dict[str, Any]:
    data = await auth_manager.verify_email_otp(params, enums.Role.CLIENT, user_agent)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/user/phone/create-otp', summary='Creates a new otp for phone verification')
async def create_phone_otp_user(params: PhoneOtpCreateRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await auth_manager.create_phone_otp(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/user/phone/verify-otp', summary='Verifies an otp for phone verification')
async def verify_phone_otp_user(params: PhoneOtpVerifyRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await auth_manager.verify_phone_otp(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/user/create-password', summary='Creates a new password for a user')
async def create_password_user(params: PassportCreateRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    await auth_manager.create_passport_for_user(params, _token)
    return {'status': 'SUCCESS'}


@sign_in_router.post('/user/sign-in')
async def sign_in(params: Annotated[EmailLoginRequest, Body()], user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]) -> dict[str, Any]:
    """
    This function handles the sign-in request for users with email and password.

    ### Args:
    - **params**: An instance of EmailLoginRequest class containing the email and password of the user attempting to sign in.
    - **user_agent**: A dictionary object containing the user agent information of the client making the request.

    ### Returns:
    - **dict[str, Any]**: A dictionary object with the following keys:
        - status: An integer representing the HTTP status code of the response (in this case, HTTP_200_OK).
        - data: A dictionary object containing the data returned.
    """
    data = await auth_manager.sign_in_handler(params, user_agent)

    return {'status': status.HTTP_200_OK, 'data': data}


@forgot_password_router.post('/user/forgot-password/create')
async def forgot_password_create(request: Annotated[ForgotPasswordCreateRequest, Body()]) -> dict[str, Any]:
    """
    Creates a forgot password request for a user and returns a dictionary
    containing the status and data of the request.

    ### Args:
    - **request**: The request object containing the necessary information for the forgot password request.
    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status and data of the forgot password request.
    """
    data = await auth_manager.fp_creation_handler(request)

    return {'status': status.HTTP_200_OK, 'data': data}


@forgot_password_router.post('/user/forgot-password/verify')
async def forgot_password_verify(request: Annotated[ForgotPasswordVerifyRequest, Body()], user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]) -> dict[str, Any]:
    """
    Perform a POST request to verify email via OTP.

    ### Args:
    - **request**: The request payload containing the user's email and verification code.
    - **user_agent**: The user agent header.
    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status code and the response data.
    """

    data = await auth_manager.fp_verification_handler(request, user_agent)

    return {'status': status.HTTP_200_OK, 'data': data}


@forgot_password_router.post('/user/forgot-password/change')
async def forgot_password_change(
    request: Annotated[ForgotPasswordChangeRequest, Body()], token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT], enums.TokenType.RESET_PASSWORD))
) -> dict[str, Any]:
    """
    Handles the POST request to change the password of a user.

    ### Args:
    - **request**: Annotated instance representing the request body.
    - **token**: Token obtained from the JWTAuthUser dependency.
    ### Returns:
    - **dict[str, Any]**: A dictionary containing the updated status and data (if any).
    """

    data = await auth_manager.fp_change_handler(request, token)

    return {'status': status.HTTP_200_OK, 'data': data}
