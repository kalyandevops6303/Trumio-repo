from typing import Annotated, Optional

from annotated_types import Len
from fastapi import HTTPException, status
from pydantic import Field, StringConstraints, field_validator, model_validator

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.models.users_availability import UsersAvailabilityUpdate
from app.server.static import enums, localization
from app.server.utils.schema_util import ObjectId, optional


class TeamInfoCreateRequest(BaseModel):
    team_type: Optional[enums.TeamType] = enums.TeamType.TEAM
    name: str
    team_logo: str = ''
    tagline: str
    email: Optional[EmailStr] = None
    email_code: Optional[str] = None
    website: Optional[str] = None
    linked_in: Optional[str] = None
    university_webpage: Optional[str] = None
    introduction: str
    education_institute: Optional[Annotated[str, StringConstraints(min_length=24, max_length=24)]] = None
    interests: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    services: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    languages_supported: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    tools: Annotated[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]], Len(min_length=1, max_length=5)] = None
    skills: Annotated[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]], Len(min_length=1, max_length=5)]
    availability: Optional[UsersAvailabilityUpdate] = None
    creation_status: Optional[enums.TeamCreationStatus] = enums.TeamCreationStatus.SAVED

    _validate_skills: Annotated[list[str], Len(min_length=1, max_length=5)]
    _validate_tools: Annotated[list[str], Len(min_length=1, max_length=5)]


class TeamInfoDraftCreateRequest(BaseModel):
    team_type: Optional[enums.TeamType] = enums.TeamType.TEAM
    name: str
    team_logo: Optional[str] = ''
    tagline: Optional[str] = None
    email: Optional[EmailStr] = None
    email_code: Optional[str] = None
    website: Optional[str] = None
    linked_in: Optional[str] = None
    university_webpage: Optional[str] = None
    introduction: Optional[str] = None
    education_institute: Optional[str] = None
    interests: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    services: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    languages_supported: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    tools: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    skills: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    availability: Optional[UsersAvailabilityUpdate] = None
    creation_status: Optional[enums.TeamCreationStatus] = enums.TeamCreationStatus.SAVED


class TeamInfoUpdateRequest(BaseModel):
    id: str = Field(..., alias='_id')
    name: Optional[str] = None
    team_logo: Optional[str] = None
    tagline: Optional[str] = None
    introduction: Optional[str] = None
    linked_in: Optional[str] = None
    university_webpage: Optional[str] = None
    services: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = Field(None, min_length=1, max_length=5)
    languages_supported: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = Field(None, min_length=1, max_length=5)
    interests: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = Field(None, min_length=1, max_length=5)
    tools: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    skills: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    availability: Optional[UsersAvailabilityUpdate] = None
    creation_status: Optional[enums.TeamCreationStatus] = enums.TeamCreationStatus.SAVED

    _validate_skills: Annotated[list[str], Len(min_length=1, max_length=5)]
    _validate_tools: Annotated[list[str], Len(min_length=1, max_length=5)]


class ClubInfoUpdateDB(BaseModel):
    team_logo: Optional[str] = None
    tagline: Optional[str] = None
    linked_in: Optional[str] = None
    interests: Optional[list[str]] = None
    tools: Optional[list[str]] = None
    skills: Optional[list[str]] = None
    university_webpage: Optional[str] = None
    introduction: Optional[str] = None
    creation_status: Optional[enums.TeamCreationStatus] = enums.TeamCreationStatus.SAVED


class TeamInfoCreateDB(BaseModel):
    name: str
    team_logo: str
    tagline: str
    team_type: enums.TeamType = enums.TeamType.TEAM
    introduction: str
    services: list[str]
    languages_supported: list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]
    tools: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = []
    skills: list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]
    availability: UsersAvailabilityUpdate
    created_by: str
    rating: float = 0
    creation_status: Optional[enums.TeamCreationStatus] = enums.TeamCreationStatus.SAVED


@optional
class TeamInfoCreateDraftDB(TeamInfoCreateDB):
    pass


class TeamInfoUpdateDB(BaseModel):
    name: Optional[str] = None
    team_logo: Optional[str] = None
    tagline: Optional[str] = None
    introduction: Optional[str] = None
    services: Optional[list[str]] = None
    languages_supported: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = Field(..., min_length=1, max_length=5)
    tools: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = []
    skills: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    availability: Optional[UsersAvailabilityUpdate] = None
    creation_status: Optional[enums.TeamCreationStatus] = enums.TeamCreationStatus.SAVED


class ClubInfoCreateDB(BaseModel):
    name: str
    team_logo: str
    tagline: str
    email: EmailStr
    website: str
    linked_in: Optional[str] = ''
    university_webpage: Optional[str] = ''
    introduction: str
    team_type: enums.TeamType = enums.TeamType.CLUB
    education_institute: str
    interests: list[str]
    tools: Optional[list[str]] = []
    skills: list[str]
    rating: float = 0
    created_by: str
    club_status: enums.ClubStatus = enums.ClubStatus.IN_REVIEW
    creation_status: Optional[enums.TeamCreationStatus] = enums.TeamCreationStatus.SAVED


@optional
class ClubInfoCreateDraftDB(ClubInfoCreateDB):
    pass


class TeamMemberInviteRequest(BaseModel):
    user_id: Optional[ObjectId] = ''
    team_id: ObjectId
    message: str
    email: Optional[EmailStr] = None
    member_type: Optional[enums.TeamMemberType] = None

    @model_validator(mode='after')
    def validate_user_id_or_email(self) -> 'TeamMemberInviteRequest':
        if bool(self.user_id) == bool(self.email):  # Both present or both absent
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_USER_ID_OR_EMAIL)
        return self


class TeamInvites(BaseModel):
    invite_data: list[TeamMemberInviteRequest]
    redirect_url: str


class TeamMemberDB(BaseModel):
    user_id: ObjectId
    team_id: ObjectId
    member_type: enums.TeamMemberType = enums.TeamMemberType.MEMBER
    is_deleted: bool = False


class TeamMemberUpdateRequest(BaseModel):
    user_id: ObjectId
    team_id: ObjectId
    member_type: Optional[enums.TeamMemberType] = enums.TeamMemberType.MEMBER
    is_deleted: bool = False


class DeepLinkToken(BaseModel):
    token: str


class TeamMemberValidateLink(BaseModel):
    token: str


class TeamMemberUpdateInvite(BaseModel):
    token: str
    status: Optional[enums.InvitationStatus] = None
    user_id: Optional[ObjectId] = None

    @field_validator('status')
    @classmethod
    def validate_status(cls, value):
        allowed_values = {enums.InvitationStatus.ACCEPTED, enums.InvitationStatus.DECLINED}
        if value not in allowed_values:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_STATUS)
        return value


class JoinRequest(BaseModel):
    team_id: Annotated[ObjectId, StringConstraints(min_length=24, max_length=24)]
    # @audit-info maybe used in future
    is_project: bool = False
    project_id: Optional[Annotated[ObjectId, StringConstraints(min_length=24, max_length=24)]] = None


class JoinRequestDB(BaseModel):
    user_id: ObjectId
    team_id: ObjectId
    # @audit-info maybe used in future
    is_project: bool
    project_id: Optional[ObjectId] = ''
    status: enums.TeamJoinRequestStatus = enums.TeamJoinRequestStatus.PENDING
