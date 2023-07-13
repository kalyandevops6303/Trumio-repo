from typing import Union

from pydantic import EmailStr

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
