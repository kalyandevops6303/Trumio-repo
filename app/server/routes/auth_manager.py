from typing import Any

from fastapi import APIRouter

from app.server.models.users import EmailCreateRequest, EmailVerifyRequest
from app.server.services import auth_manager
from app.server.static import enums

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
