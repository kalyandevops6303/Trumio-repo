from typing import Annotated

from pydantic import Field, StringConstraints

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel


class EmailLoginRequest(BaseModel):
    email: EmailStr = Field(..., description='Email of the user to be logged in', examples=['user@example.com'])
    password: Annotated[str, StringConstraints(min_length=4, max_length=100, strip_whitespace=True)] = Field(..., description='Password of the user to be logged in', examples=['password'])


class ForgotPasswordCreateRequest(BaseModel):
    email: EmailStr = Field(..., description='Email of the user for which the forgot password request is to be created', examples=['user@example.com'])


class ForgotPasswordVerifyRequest(ForgotPasswordCreateRequest):
    code: str = Field(..., description='Code of the OTP', examples=['1234'])


class ForgotPasswordChangeRequest(BaseModel):
    new_password: Annotated[str, StringConstraints(min_length=5, max_length=30, strip_whitespace=True)] = Field(..., description='New password of the user', examples=['password'])


class DelegateSignupCreateRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=5, max_length=30, strip_whitespace=True)]


class ValidateTokenRequest(BaseModel):
    request_token: str = Field(
        ...,
        description='Validate whether the user is logged in with a valid invitation token',
        examples=['W9uX2JJcjIzMjIyQHlvcG1haWwlUk5fQ0xJRU5UIiwidG9rZW5fdHlwZSI6ImJlYXJlciIsImlhdCI6MTc0MzcxNTgzNSwiZXhwIjoM1fQ'],
    )
