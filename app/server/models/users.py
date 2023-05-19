from typing import Optional

from pydantic import constr

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.static.enums import AccountStatus, OAuthType, Role

# class UserCreateRequest(BaseModel):
#     email: EmailStr
#     password: constr(min_length=5, max_length=30, strip_whitespace=True)
#     country_code: constr(min_length=1, max_length=5, strip_whitespace=True)
#     phone: constr(min_length=1, max_length=20, strip_whitespace=True)


class UserOAuthCreateRequest(BaseModel):
    email: EmailStr
    email_verified: bool
    at_hash: str
    iss: str
    azp: str
    aud: str
    sub: str
    hd: str
    iat: int
    exp: int


class EmailCreateRequest(BaseModel):
    email: EmailStr


class EmailVerifyRequest(BaseModel):
    email: EmailStr
    code: str


class UserUpdateRequest(BaseModel):
    country_code: Optional[constr(min_length=1, max_length=5, strip_whitespace=True)]
    phone: Optional[constr(min_length=1, max_length=30, strip_whitespace=True)]
    password: Optional[constr(min_length=5, max_length=30, strip_whitespace=True)]
    oauth_type: Optional[OAuthType]
    email_verified: Optional[bool]
    phone_verified: Optional[bool]
    checkpoint: Optional[int]


class UserCreateDB(BaseModel):
    email: str
    country_code: str = ''
    phone: str = ''
    user_type: Role
    email_verified: bool = False
    mobile_verified: bool = False
    checkpoint: int = 0
    oauth_type: OAuthType = OAuthType.NONE
    account_status: AccountStatus = AccountStatus.ACTIVE
