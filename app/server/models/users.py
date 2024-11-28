from typing import Optional

from fastapi import HTTPException, status
from pydantic import constr, validator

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

    @validator('code')
    def validate_code(cls, code):
        if len(code) != 4:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Code should have 4 digits')
        if not code.isdigit():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Code should only contain digits')
        return code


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
    country_id: Optional[str]
    # --------------------
    password: Optional[constr(min_length=5, max_length=30, strip_whitespace=True)]
    oauth_type: Optional[OAuthType]
    email_verified: Optional[bool]
    phone_verified: Optional[bool]
    checkpoint: Optional[Checkpoint]
    app_roles: Optional[list[str]]
    is_flextern: Optional[bool]


class UserCreateDB(BaseModel):
    email: str
    country_code: str = ''
    phone: str = ''
    # --------------------
    # @audit-info This is temporary for now.
    country_id: str = ''
    # --------------------
    user_type: Role
    email_verified: bool = False
    phone_verified: bool = False
    checkpoint: Checkpoint = Checkpoint.CREATE_PASSWORD
    oauth_type: OAuthType = OAuthType.NONE
    account_status: AccountStatus = AccountStatus.ACTIVE
    retry_count: int = 0
    app_roles: list[str] = []
    is_flextern: bool = False


class UserCreateDBV2(UserCreateDB):
    timezone: Optional[str] = None


class UserUpdateDB(BaseModel):
    country_code: Optional[str]
    phone: Optional[str]
    # --------------------
    # @audit-info This is temporary for now.
    country_id: Optional[str]
    # --------------------
    password: Optional[str]
    oauth_type: Optional[OAuthType]
    email_verified: Optional[bool]
    phone_verified: Optional[bool]
    checkpoint: Optional[Checkpoint]
    is_deleted: Optional[bool]
    account_status: Optional[AccountStatus]
    app_roles: Optional[list[str]]
    is_flextern: Optional[bool]


class UserUpdateDBV2(UserUpdateDB):
    timezone: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ReportedByUser(BaseModel):
    user_id: str
    user_type: Role


class UserReportRequest(BaseModel):
    user_id: constr(min_length=24, max_length=24)
    description: constr(min_length=5, max_length=500)
    # reason: list[UserReportReason]


class UserReportDB(BaseModel):
    reported_by: ReportedByUser
    user_id: str
    description: str
    # reason: list[UserReportReason]
    user_type: Role
