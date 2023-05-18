from datetime import timedelta
from typing import Any

import app.server.database.core_data as core_service
from app.server.models.otp_models import EmailOtpCreateDB
from app.server.models.users import EmailCreateRequest
from app.server.static.collections import Collections
from app.server.utils.otp_utils import generate_otp


async def create_email_otp(params: EmailCreateRequest) -> dict[str, Any]:
    email_data = params.dict()

    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email_data['email'], 'is_used': False})

    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    otp = generate_otp()

    otp_data = {'email': email_data['email'], 'code': otp[0], 'is_used': False, 'expiry': int(timedelta(minutes=5).total_seconds())}

    otp_data = EmailOtpCreateDB(**otp_data)

    await core_service.create_one(Collections.EMAIL_OTP_COLLECTION, otp_data)

    # TODO: send email logic

    return {'message': 'otp sent successfully'}
