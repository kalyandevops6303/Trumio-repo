from typing import Literal, Optional

from pydantic.fields import Field

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel, PyObjectId
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class InvitedFor(BaseModel):
    project_id: Optional[ObjectId] = ''
    team_id: Optional[ObjectId] = ''
    invitation_type: enums.InvitationType
    role: Optional[str] = ''


class InvitedBy(BaseModel):
    team_id: Optional[ObjectId] = ''
    user_id: ObjectId
    entity: enums.Entity


# subclass that extends InvitedBy model
class InvitedByFlexternInvitation(InvitedBy):
    delegate_user_id: Optional[ObjectId] = ''


class Invitee(BaseModel):
    team_id: Optional[ObjectId] = ''
    user_id: Optional[str] = ''  # user id can be an email or a user id
    entity: enums.Entity
    token: str
    email: Optional[EmailStr] = ''
    token_expiry: Optional[int] = 0


class OrgInvitee(Invitee):
    app_role: enums.Role
    list_of_department_id: Optional[list[ObjectId]] = None
    list_of_cohort_id: Optional[list[ObjectId]] = None


class InvitationCreateDB(BaseModel):
    user_status: enums.UserStatus
    invitation_status: enums.InvitationStatus
    invitation_by: InvitedBy
    invitation_for: InvitedFor
    invitation_to: Invitee
    invitation_message: str
    redirect_url: str
    has_visited: bool = False


class InvitedByRequest(BaseModel):
    team_id: Optional[ObjectId] = None


class InviteeRequest(BaseModel):
    team_ids: Optional[list[ObjectId]] = None
    user_ids: Optional[list[ObjectId]] = None
    email_ids: Optional[list[EmailStr]] = None


class InvitedForRequest(BaseModel):
    project_id: Optional[ObjectId] = None
    team_id: Optional[ObjectId] = None
    role: Optional[str] = None


class InvitationCreateRequest(BaseModel):
    invitation_type: enums.InvitationType
    message: Optional[str] = None
    redirect_url: str
    from_entity: InvitedByRequest
    to_entity: InviteeRequest
    invited_for: InvitedForRequest


class RequestFrom(BaseModel):
    entity: enums.Entity
    user_id: ObjectId
    team_id: Optional[ObjectId] = ''
    org_slug_id: Optional[ObjectId] = ''


class RequestsTo(BaseModel):
    user_ids: Optional[list[str]] = []
    team_ids: Optional[list[str]] = []
    email_ids: Optional[list[EmailStr]] = []


class RequestTo(BaseModel):
    user_id: Optional[ObjectId] = ''
    team_id: Optional[ObjectId] = ''
    email_id: Optional[EmailStr] = ''


# Only project_id would mean that the request has come from the client.
# Only team_id would mean that the request has come as an invitation / join request.
# Both project_id and team_id along with the role would mean that the request has come from a team for a specific role.
class RequestFor(BaseModel):
    project_id: Optional[ObjectId] = ''
    team_id: Optional[ObjectId] = ''
    # Role is only provided when team is inviting a talent for a project
    # for a specific role.
    role: Optional[str] = ''
    member_type: Optional[enums.TeamMemberType] = enums.TeamMemberType.MEMBER.value


class CreateRequest(BaseModel):
    message: Optional[str] = ''
    requests_to: RequestsTo
    request_for: RequestFor


class CreateRequestDB(BaseModel):
    user_status: enums.UserStatus = enums.UserStatus.REGISTERED
    request_type: enums.RequestType = enums.RequestType.INVITATION
    request_status: enums.RequestStatus = enums.RequestStatus.PENDING
    request_from: RequestFrom
    request_to: RequestTo
    request_for: RequestFor
    message: str
    head_message: str = ''
    body_message: str = ''
    has_visited: bool = False


class FlexternInvitationRequest(BaseModel):
    email: EmailStr = Field(..., description='Email of the flextern to be invited', examples=['user@example.com'])
    invitation_type: Literal[enums.FlexternInvitationType.FLEXTERN_TALENT, enums.FlexternInvitationType.FLEXTERN_CLIENT, enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE] = Field(
        ..., description='Type of invitation to be sent', examples=['FLEXTERN_TALENT']
    )
    org_name: str = Field(..., description='Name of the organization to be invited', examples=['TRUMIO'])


class ProjectFlexternInvitationRequest(BaseModel):
    email: EmailStr = Field(..., description='Email of the flextern to be invited', examples=['user@example.com'])
    invitation_type: Literal[enums.FlexternInvitationType.FLEXTERN_PROJECT] = Field(..., description='Type of invitation to be sent', examples=['FLEXTERN_PROJECT'])
    project_id: ObjectId = Field(..., description='ID of the project to be invited', examples=['674c8739123418d7c834bf02'])
    role_id: ObjectId = Field(..., description='ID of the role to be invited', examples=['6486a8e3e402d96bc5678d39'])


class DelegateInvitationRequest(BaseModel):
    email: EmailStr = Field(..., description='Email of the delegate to be invited', examples=['user@example.com'])
    invitation_type: Literal[enums.DelegateInvitationType.FULL_ACCESS] = Field(
        default=enums.DelegateInvitationType.FULL_ACCESS, description='Type of invitation to be sent', examples=[enums.DelegateInvitationType.FULL_ACCESS.value]
    )


class Members(BaseModel):
    user_id: ObjectId


class Workers(Members):
    submitted_at: Optional[int] = 0
    marked_complete: Optional[bool] = False


class DelegateInvitationDB(BaseModel):
    user_status: enums.UserStatus = enums.UserStatus.UNREGISTERED
    invited_by: InvitedBy
    invitee: Invitee
    invitation_type: enums.DelegateInvitationType = enums.DelegateInvitationType.FULL_ACCESS


class FlexternInvitationDB(BaseModel):
    user_status: enums.UserStatus = enums.UserStatus.UNREGISTERED
    invited_by: InvitedByFlexternInvitation
    invitee: Invitee
    invitation_type: enums.FlexternInvitationType = enums.FlexternInvitationType.FLEXTERN_TALENT
    org_slug_id: Optional[ObjectId] = Field(default_factory=PyObjectId)


class FlexternProjectInvitationDB(BaseModel):
    user_status: enums.UserStatus = enums.UserStatus.UNREGISTERED
    invited_by: InvitedBy
    invitee: Invitee
    invitation_type: enums.FlexternInvitationType = enums.FlexternInvitationType.FLEXTERN_PROJECT
    org_slug_id: Optional[ObjectId] = ''
    project_id: ObjectId
    role_id: ObjectId
    is_assigned_to_project: bool = False


class CreatedBy(BaseModel):
    entity_id: ObjectId
    entity_type: enums.Entity


class ProjectTeamAllocationRequest(BaseModel):
    project_id: ObjectId
    email: EmailStr
