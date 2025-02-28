from typing import Annotated

from pydantic import StringConstraints

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel


class EmailLoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=4, max_length=100, strip_whitespace=True)]


class ForgotPasswordCreateRequest(BaseModel):
    email: EmailStr


class ForgotPasswordVerifyRequest(ForgotPasswordCreateRequest):
    code: str


class ForgotPasswordChangeRequest(BaseModel):
    new_password: Annotated[str, StringConstraints(min_length=5, max_length=30, strip_whitespace=True)]


class DelegateSignupCreateRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=5, max_length=30, strip_whitespace=True)]


class ValidateTokenRequest(BaseModel):
    request_token: str
