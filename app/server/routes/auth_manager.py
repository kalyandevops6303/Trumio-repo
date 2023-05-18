from typing import Any

from fastapi import APIRouter

from app.server.models.users import EmailCreateRequest
from app.server.services import auth_manager

router = APIRouter()


@router.post('/email/create-otp', summary='Creates a new otp for email verification')
async def create_email_otp(params: EmailCreateRequest) -> dict[str, Any]:
    data = await auth_manager.create_email_otp(params)
    return {'data': data, 'status': 'SUCCESS'}
