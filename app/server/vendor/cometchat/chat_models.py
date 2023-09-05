from enum import Enum
from typing import Any, Optional

from pydantic import Field, HttpUrl, constr, root_validator

from app.server.models.generic import BaseModel


class Endpoints(str, Enum):
    API_KEYS = '/apikeys'
    API_KEY = '/apikeys/{apiKey}'
    # ROLES = '/roles'
    USERS = '/users'
    USER = '/users/{uid}'
    USER_AUTH_TOKEN = '/users/{uid}/auth_tokens'
    GROUPS = '/groups'
    GROUP = '/groups/{guid}'
    GROUP_MEMBERS = '/groups/{guid}/members'
    GROUP_MEMBER = '/groups/{guid}/members/{uid}'
    MESSAGES = '/messages'
    MESSAGE = '/messages/{id}'
    USER_MESSAGES = '/users/{uid}/messages'
    GROUP_MESSAGES = '/groups/{guid}/messages'
    BOT_MESSAGES = '/bots/{uid}/messages'
    CONVERSATIONS = '/conversations'
    USER_CONVERSATION = '/users/{uid}/conversation'
    GROUP_CONVERSATION = '/groups/{guid}/conversation'


class PrivateData(BaseModel):
    email: Optional[str]
    contactNumber: Optional[str]


class CometChatUserCreateRequest(BaseModel):
    uid: str
    name: str
    avatar: Optional[HttpUrl]
    link: Optional[HttpUrl]
    role: str
    metadata: Optional[dict[str, Any]]
    tags: Optional[list[str]]
    withAuthToken: bool = True


class CometChatUserUpdateRequest(BaseModel):
    name: Optional[str]
    avatar: Optional[HttpUrl]
    link: Optional[HttpUrl]
    role: Optional[str]
    metadata: Optional[dict[str, Any]]
    tags: Optional[list[str]]

    class Config:
        fields = {'metadata': {'alias': 'metadata', 'extra': 'allow'}}


class GroupType(str, Enum):
    PUBLIC = 'public'
    PRIVATE = 'private'
    PASSWORD = 'password'


class GroupCategory(str, Enum):
    PROJECT_GROUP = 'project_group'
    CUSTOM_GROUP = 'custom_group'


class GroupMetadata(BaseModel):
    category = GroupCategory.PROJECT_GROUP

    class Config:
        extra = 'allow'


class MemberScopes(BaseModel):
    admins: list[str]
    moderators: Optional[list[str]]
    participants: Optional[list[str]]
    usersToBan: Optional[list[str]]


class GroupCreateRequest(BaseModel):
    guid: constr(max_length=100)
    name: str = Field(..., max_length=100)
    type: Optional[GroupType] = GroupType.PRIVATE
    password: Optional[str]
    icon: Optional[HttpUrl]
    description: Optional[constr(max_length=255)]
    metadata: Optional[GroupMetadata]
    owner: Optional[str]
    tags: Optional[list[str]] = Field(None, max_items=25)
    members: Optional[MemberScopes]

    @root_validator
    def password_required_if_private(cls, values):
        type_ = values.get('type')
        password = values.get('password')
        if type_ == 'password' and not password:
            raise ValueError('Password required for a password-protected group.')
        return values
