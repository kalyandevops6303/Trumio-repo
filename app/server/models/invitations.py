from typing import Optional

from app.server.models.generic import BaseModel
from app.server.static import enums


class InvitedFor(BaseModel):
    project_id: Optional[str] = ''
    team_id: Optional[str] = ''
    invitation_type: enums.InvitationType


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
    invited_by: InvitedBy
    invited_for: InvitedFor
    invitee: Invitee
    invite_message: str
    redirect_url: str
