from typing import Optional

from pydantic import Field, constr

from app.server.models.generic import BaseModel
from app.server.models.users_availability import UsersAvailabilityUpdate
from app.server.static.enums import TeamMemberStatus


class TeamInfoCreateRequest(BaseModel):
    name: str
    team_logo: str = ''
    tagline: str
    introduction: str
    services: list[constr(min_length=24, max_length=24)] = Field(..., min_items=1)
    languages_supported: list[constr(min_length=24, max_length=24)] = Field(..., min_items=1)
    tools: list[str]
    skills: list[constr(min_length=24, max_length=24)] = Field(..., min_items=1)
    timezone: str
    availability: UsersAvailabilityUpdate


class TeamInfoUpdateRequest(BaseModel):
    id: str = Field(..., alias='_id')
    name: Optional[str]
    team_logo: Optional[str] = ''
    tagline: Optional[str]
    introduction: Optional[str]
    services: Optional[list[constr(min_length=24, max_length=24)]]
    languages_supported: Optional[list[constr(min_length=24, max_length=24)]]
    tools: Optional[list[constr(min_length=24, max_length=24)]]
    skills: Optional[list[constr(min_length=24, max_length=24)]]
    timezone: Optional[str]
    availability: Optional[UsersAvailabilityUpdate]


class TeamInfoCreateDB(BaseModel):
    name: str
    team_logo: str
    tagline: str
    introduction: str
    services: list[str]
    languages_supported: list[constr(min_length=24, max_length=24)] = Field(..., min_items=1)
    tools: list[constr(min_length=24, max_length=24)] = Field(..., min_items=1)
    skills: list[constr(min_length=24, max_length=24)] = Field(..., min_items=1)
    timezone: str
    availability: UsersAvailabilityUpdate
    created_by: str


class TeamMemberInviteRequest(BaseModel):
    user_id: str
    team_id: str
    message: str


class TeamMemberDB(BaseModel):
    user_id: str
    team_id: str
    status: list[TeamMemberStatus] = Field(..., min_items=1)


class TeamMemberUpdateRequest(BaseModel):
    user_id: str
    team_id: str
    status: list[TeamMemberStatus] = Field(..., min_items=1)
