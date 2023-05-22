from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, status

from app.server.middlewares.headers import get_user_agent
from app.server.models.auth import EmailLoginRequest, ForgotPasswordRequest
from app.server.models.otp_models import PhoneOtpCreateRequest, PhoneOtpVerifyRequest
from app.server.models.passport import PassportCreateRequest
from app.server.models.users import EmailCreateRequest, EmailVerifyRequest
from app.server.services import auth_manager
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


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


@router.post('/user/sign-in')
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


@router.post('/user/forgot-password/create-otp')
async def forgot_password_create(request: Annotated[ForgotPasswordRequest, Body(embed=True)]) -> dict[str, Any]:
    """
    Creates a new one-time password for a user who has forgotten their password, as
    part of the forgot password flow. Expects a POST request with a JSON body
    containing a `ForgotPasswordRequest` object. Returns a dictionary with a
    `status` key set to `HTTP_200_OK` and a `data` key set to the result of the
    `forgot_password_creation_handler` method of the `auth_manager`.

    ### Args:
    - **request**: The request object containing information about the user.
    ### Returns:
    - **dict[str, Any]**: A dictionary containing keys `status` and `data`.
    """
    data = await auth_manager.forgot_password_creation_handler(request)

    return {'status': status.HTTP_200_OK, 'data': data}


@router.post('/user/forgot-password/verify-otp')
async def forgot_password_verify(
    request: Annotated[ForgotPasswordRequest, Body(embed=True)], code: Annotated[str, Body(embed=True)], user_agent: Annotated[dict[str, Any], Depends(get_user_agent)]
) -> dict[str, Any]:
    """
    Post request to verify the OTP code for a user who forgot their password.

    ### Args:
    - **request**: A request object containing the user's email and the OTP code.
    - **code**: The OTP code to verify.
    - **user_agent**: The user agent information.
    ### Returns:
    - **dict[str, Any]**: A dictionary containing a status code and data related to the request.
    """
    data = await auth_manager.forgot_password_verification_handler(request, code, user_agent)

    return {'status': status.HTTP_200_OK, 'data': data}


@router.post('/user/forgot-password/change')
async def forgot_password_change(request: Annotated[ForgotPasswordRequest, Body(embed=True)], passport: Annotated[str, Body(embed=True)], token: Annotated[str, Body(embed=True)]) -> dict[str, Any]:
    """
    POST request to change a user's forgotten password.

    ### Args:
    - **request**: The request object containing user's email and password.
    - **passport**: The passport token.
    - **token**: The token generated for the user.

    ### Returns:
    - dict[str, Any]: A dictionary containing the status code and response data.
    """
    data = await auth_manager.change_password_handler(request, passport, token)

    return {'status': status.HTTP_200_OK, 'data': data}
