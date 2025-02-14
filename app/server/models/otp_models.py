from typing import Annotated

from fastapi import HTTPException, status
from pydantic import StringConstraints, field_validator

from app.server.models import model_validators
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
    phone: Annotated[str, StringConstraints(min_length=4)]

    @field_validator('phone')
    def validate_phone(cls, phone, values):
        country_code = values.get('country_code')
        return model_validators.validate_and_normalize_phone(phone, country_code)


class PhoneOtpVerifyRequest(BaseModel):
    country_code: str
    phone: str
    code: str
    country_id: str

    # TODO[pydantic]: We couldn't refactor the `validator`, please replace it by `field_validator` manually.
    # Check https://docs.pydantic.dev/dev-v2/migration/#changes-to-validators for more information.
    @field_validator('phone')
    def validate_phone(cls, phone, values):
        country_code = values.get('country_code')
        return model_validators.validate_and_normalize_phone(phone, country_code)

    @field_validator('code')
    @classmethod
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
