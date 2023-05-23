from pydantic import constr

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel


class EmailLoginRequest(BaseModel):
    email: EmailStr
    password: constr(min_length=4, max_length=100, strip_whitespace=True)


class ForgotPasswordCreateRequest(BaseModel):
    email: EmailStr


class ForgotPasswordChangeRequest(ForgotPasswordCreateRequest):
    code: str
    password: str
