from typing import Optional

from pydantic import constr

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.static.enums import AccountStatus, Checkpoint, OAuthType, Role


class EmailCreateRequest(BaseModel):
    email: EmailStr
    user_type: Role = Role.TALENT


class EmailVerifyRequest(BaseModel):
    email: EmailStr
    user_type: Role = Role.TALENT
    code: str


class SuperAdminCreateRequest(BaseModel):
    email: EmailStr
    country_code: str
    phone: str
    password: str


class UserUpdateRequest(BaseModel):
    country_code: Optional[constr(min_length=1, max_length=5, strip_whitespace=True)]
    phone: Optional[constr(min_length=1, max_length=30, strip_whitespace=True)]
    # --------------------
    # @audit-info This is temporary for now.
    iso_code: Optional[str]
    country_name: Optional[str]
    # --------------------
    password: Optional[constr(min_length=5, max_length=30, strip_whitespace=True)]
    oauth_type: Optional[OAuthType]
    email_verified: Optional[bool]
    phone_verified: Optional[bool]
    checkpoint: Optional[Checkpoint]


class UserCreateDB(BaseModel):
    email: str
    country_code: str = ''
    phone: str = ''
    # --------------------
    # @audit-info This is temporary for now.
    iso_code: str = ''
    country_name: str = ''
    # --------------------
    user_type: Role
    email_verified: bool = False
    phone_verified: bool = False
    checkpoint: Checkpoint = Checkpoint.CREATE_PASSWORD
    oauth_type: OAuthType = OAuthType.NONE
    account_status: AccountStatus = AccountStatus.ACTIVE


class UserUpdateDB(BaseModel):
    country_code: Optional[str]
    phone: Optional[str]
    # --------------------
    # @audit-info This is temporary for now.
    iso_code: Optional[str]
    country_name: Optional[str]
    # --------------------
    password: Optional[str]
    oauth_type: Optional[OAuthType]
    email_verified: Optional[bool]
    phone_verified: Optional[bool]
    checkpoint: Optional[Checkpoint]
    is_deleted: Optional[bool]
