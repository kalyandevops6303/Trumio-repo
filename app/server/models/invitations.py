from typing import Optional, Union

from pydantic import EmailStr, Field

from app.server.models.generic import BaseModel
from app.server.static import enums


class InvitationIds(BaseModel):
    project_id: str = ''
    team_id: str = ''


class InvitationCreateDB(BaseModel):
    user_id: Union[str, EmailStr]
    user_type: enums.Role
    user_status: enums.InvitationStatus
    invitation_type: enums.InvitationType
    invited_by: str
    invited_for: InvitationIds


class InvitedBy(BaseModel):
    type: enums.ProfileType
    id: str = Field(..., alias='_id')
    user_id: Optional[str] = ''


class InviteeId(BaseModel):
    type: enums.ProfileType
    id: str = Field(alias='_id', default='')


class TeamInvitationCreateDB(BaseModel):
    user_status: enums.UserStatus
    invite_status: enums.InvitationStatus
    invitation_type: enums.InvitationType
    invited_by: InvitedBy
    invited_for: InvitationIds
    invitee: InviteeId
    invite_message: str
    # expires_at: int
    redirect_url: str
    # token: str
