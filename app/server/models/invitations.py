from typing import Optional

from pydantic import EmailStr, constr

from app.server.models.generic import BaseModel
from app.server.static import enums


class InvitedFor(BaseModel):
    project_id: Optional[str] = ''
    team_id: Optional[str] = ''
    invitation_type: enums.InvitationType
    role: Optional[str] = ''


class InvitedBy(BaseModel):
    team_id: Optional[str] = ''
    user_id: str
    entity: enums.Entity


class Invitee(BaseModel):
    team_id: Optional[str] = ''
    user_id: Optional[str] = ''
    entity: enums.Entity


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
    team_id: Optional[constr(min_length=24, max_length=24)]


class InviteeRequest(BaseModel):
    team_ids: Optional[list[constr(min_length=24, max_length=24)]]
    user_ids: Optional[list[constr(min_length=24, max_length=24)]]
    email_ids: Optional[list[EmailStr]]


class InvitedForRequest(BaseModel):
    project_id: Optional[constr(min_length=24, max_length=24)]
    team_id: Optional[constr(min_length=24, max_length=24)]
    role: Optional[str]


class InvitationCreateRequest(BaseModel):
    invitation_type: enums.InvitationType
    message: Optional[str]
    redirect_url: str
    from_entity: InvitedByRequest
    to_entity: InviteeRequest
    invited_for: InvitedForRequest
