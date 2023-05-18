from typing import Any

from fastapi import APIRouter

from app.server.models.users import EmailCreateRequest, EmailVerifyRequest
from app.server.services import auth_manager
from app.server.static import enums

router = APIRouter()


@router.post('/talent/email/create-otp', summary='Creates a new otp for email verification')
async def create_email_otp(params: EmailCreateRequest) -> dict[str, Any]:
    data = await auth_manager.create_email_otp(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/talent/email/verify-otp', summary='Verifies an otp for email verification')
async def verify_email_otp(params: EmailVerifyRequest) -> dict[str, Any]:
    data = await auth_manager.verify_email_otp(params, enums.Role.TALENT)
    return {'data': data, 'status': 'SUCCESS'}
