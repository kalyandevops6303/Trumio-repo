from typing import Annotated

from fastapi import HTTPException, status
from pydantic import Field, StringConstraints, field_validator, model_validator

from app.server.models import model_validators
from app.server.models.generic import BaseModel
from app.server.static.enums import Role
from app.server.utils.schema_util import ObjectId


class EmailOtpCreateDB(BaseModel):
    email: str
    code: str
    is_used: bool = False
    expiry: int
    user_type: Role


class PhoneOtpCreateRequest(BaseModel):
    country_code: str = Field(..., description='Country code of the phone number', examples=['+1'])
    phone: Annotated[str, StringConstraints(min_length=4)] = Field(..., description='Phone number of the user', examples=['1234567890'])

    @model_validator(mode='after')
    def validate_phone(self):
        model_validators.validate_and_normalize_phone(self.phone, self.country_code)
        return self


class PhoneOtpVerifyRequest(BaseModel):
    country_code: str = Field(..., description='Country code of the phone number', examples=['+1'])
    phone: Annotated[str, StringConstraints(min_length=4)] = Field(..., description='Phone number of the user', examples=['1234567890'])
    code: str = Field(..., description='Code of the OTP', examples=['1234'])
    country_id: ObjectId = Field(..., description='Country ID of the user', examples=['674c8739123418d7c834bf02'])

    @model_validator(mode='after')
    def validate_phone(self):
        model_validators.validate_and_normalize_phone(self.phone, self.country_code)
        return self

    @field_validator('code')
    def validate_code(cls, code: str):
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
    user_id: ObjectId
    user_type: Role
