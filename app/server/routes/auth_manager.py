from typing import Any

from fastapi import APIRouter, Depends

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
async def verify_email_otp_talent(params: EmailVerifyRequest) -> dict[str, Any]:
    data = await auth_manager.verify_email_otp(params, enums.Role.TALENT)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/client/email/create-otp', summary='Creates a new otp for email verification')
async def create_email_otp_client(params: EmailCreateRequest) -> dict[str, Any]:
    data = await auth_manager.create_email_otp(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/client/email/verify-otp', summary='Verifies an otp for email verification and creates a Client type user')
async def verify_email_otp_client(params: EmailVerifyRequest) -> dict[str, Any]:
    data = await auth_manager.verify_email_otp(params, enums.Role.CLIENT)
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
