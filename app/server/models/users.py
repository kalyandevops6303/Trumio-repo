from typing import Annotated, Optional

from fastapi import HTTPException, status
from pydantic import Field, StringConstraints, field_validator

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.static.enums import AccountStatus, Checkpoint, OAuthType, Role
from app.server.utils.schema_util import ObjectId


class EmailCreateRequest(BaseModel):
    email: EmailStr = Field(..., description='Email of the user to be created', examples=['user@example.com'])
    user_type: Role = Field(default=Role.TALENT, description='Type of user to be created', examples=[Role.TALENT.value])


class EmailVerifyRequest(BaseModel):
    email: EmailStr
    user_type: Role = Role.TALENT
    code: str

    @field_validator('code')
    @classmethod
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
    country_code: Optional[Annotated[str, StringConstraints(min_length=1, max_length=5, strip_whitespace=True)]] = None
    phone: Optional[Annotated[str, StringConstraints(min_length=1, max_length=30, strip_whitespace=True)]] = None
    # --------------------
    # @audit-info This is temporary for now.
    country_id: Optional[ObjectId] = None
    # --------------------
    password: Optional[Annotated[str, StringConstraints(min_length=5, max_length=30, strip_whitespace=True)]] = None
    oauth_type: Optional[OAuthType] = None
    email_verified: Optional[bool] = None
    phone_verified: Optional[bool] = None
    checkpoint: Optional[Checkpoint] = None
    app_roles: Optional[list[ObjectId]] = None
    is_flextern: Optional[bool] = None


class UserCreateDB(BaseModel):
    email: str
    country_code: str = ''
    phone: str = ''
    # --------------------
    # @audit-info This is temporary for now.
    country_id: ObjectId = ''
    # --------------------
    user_type: Role
    email_verified: bool = False
    phone_verified: bool = False
    checkpoint: Checkpoint = Checkpoint.CREATE_PASSWORD
    oauth_type: OAuthType = OAuthType.NONE
    account_status: AccountStatus = AccountStatus.ACTIVE
    retry_count: int = 0
    app_roles: list[ObjectId] = []
    is_flextern: bool = False


class OrgUserCreateDB(UserCreateDB):
    list_of_department_id: list[ObjectId] = []


class UserCreateDBV2(UserCreateDB):
    timezone: Optional[str] = None


class UserUpdateDB(BaseModel):
    country_code: Optional[str] = None
    phone: Optional[str] = None
    # --------------------
    # @audit-info This is temporary for now.
    country_id: Optional[ObjectId] = None
    # --------------------
    password: Optional[str] = None
    oauth_type: Optional[OAuthType] = None
    email_verified: Optional[bool] = None
    phone_verified: Optional[bool] = None
    checkpoint: Optional[Checkpoint] = None
    is_deleted: Optional[bool] = None
    account_status: Optional[AccountStatus] = None
    app_roles: Optional[list[str]] = None
    is_flextern: Optional[bool] = None


class UserUpdateDBV2(UserUpdateDB):
    timezone: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ReportedByUser(BaseModel):
    user_id: ObjectId
    user_type: Role


class UserReportRequest(BaseModel):
    user_id: ObjectId
    description: Annotated[str, StringConstraints(min_length=5, max_length=500)]
    # reason: list[UserReportReason]


class UserReportDB(BaseModel):
    reported_by: ReportedByUser
    user_id: ObjectId
    description: str
    # reason: list[UserReportReason]
    user_type: Role
