from fastapi import HTTPException, status
from pydantic import validator

from app.server.models.generic import BaseModel
from app.server.static.enums import Role


class EmailOtpCreateDB(BaseModel):
    email: str
    code: str
    is_used: bool = False
    expiry: int
    user_type: Role


class PhoneOtpCreateRequest(BaseModel):
    country_code: str
    phone: str

    @validator('country_code')
    def validate_country_code(cls, country_code):
        if not country_code.startswith('+'):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Country code should start with '+'")
        if not country_code[1:].isdigit():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Country code should only contain digits after '+'")
        return country_code

    @validator('phone')
    def validate_phone(cls, phone):
        if not phone.isdigit():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Phone number should only contain digits')
        return phone


class PhoneOtpVerifyRequest(BaseModel):
    country_code: str
    phone: str
    code: str

    @validator('country_code')
    def validate_country_code(cls, country_code):
        if not country_code.startswith('+'):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Country code should start with '+'")
        if not country_code[1:].isdigit():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Country code should only contain digits after '+'")
        return country_code

    @validator('phone')
    def validate_phone(cls, phone):
        if not phone.isdigit():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Phone number should only contain digits')
        return phone

    @validator('code')
    def validate_code(cls, code):
        if len(code) != 4:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Code should have 4 digits')
        if not code.isdigit():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Code should only contain digits')
        return code


class PhoneOtpCreateDB(BaseModel):
    country_code: str
    phone: str
    code: str
    is_used: bool = False
    expiry: int
    user_id: str
    user_type: Role
