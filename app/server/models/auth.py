from typing import Optional

from fastapi import HTTPException, status
from pydantic import constr, validator

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel


class EmailLoginRequest(BaseModel):
    email: EmailStr
    password: constr(min_length=4, max_length=100, strip_whitespace=True)


class PhoneNumber(BaseModel):
    country_code: str
    number: str


class ForgotPasswordRequest(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[PhoneNumber] = None

    @validator('phone', always=True)
    def check_email_or_phone(cls, phone, values):
        if not values.get('email') and not phone:
            # Raised when neither email nor phone is provided
            raise HTTPException(status_code=status.HTTP_406_NOT_ACCEPTABLE, detail='Email or phone is required!')
        # NOTE: mypy not letting this through
        # elif values.get('email') and phone:
        #     # Raised when both email and phone are provided
        #     raise HTTPException(status_code=status.HTTP_406_NOT_ACCEPTABLE, detail='Both email and phone are not required!')

        return phone
