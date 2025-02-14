from enum import Enum
from typing import Annotated, Any, Optional

from pydantic import ConfigDict, Field, HttpUrl, StringConstraints, model_validator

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
    email: Optional[str] = None
    contactNumber: Optional[str] = None


class CometChatUserCreateRequest(BaseModel):
    uid: str
    name: str
    avatar: Optional[HttpUrl] = None
    link: Optional[HttpUrl] = None
    role: str
    metadata: Optional[dict[str, Any]] = None
    tags: Optional[list[str]] = None
    withAuthToken: bool = True


class CometChatUserUpdateRequest(BaseModel):
    name: Optional[str] = None
    avatar: Optional[HttpUrl] = None
    link: Optional[HttpUrl] = None
    role: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None
    tags: Optional[list[str]] = None
    # TODO[pydantic]: The following keys were removed: `fields`.
    # Check https://docs.pydantic.dev/dev-v2/migration/#changes-to-config for more information.
    model_config = ConfigDict(fields={'metadata': {'alias': 'metadata', 'extra': 'allow'}})


class GroupType(str, Enum):
    PUBLIC = 'public'
    PRIVATE = 'private'
    PASSWORD = 'password'


class GroupCategory(str, Enum):
    PROJECT_GROUP = 'project_group'
    CUSTOM_GROUP = 'custom_group'


class GroupMetadata(BaseModel):
    category: GroupCategory = GroupCategory.PROJECT_GROUP
    model_config = ConfigDict(extra='allow')


class MemberScopes(BaseModel):
    admins: list[str]
    moderators: Optional[list[str]] = None
    participants: Optional[list[str]] = None
    usersToBan: Optional[list[str]] = None


class GroupCreateRequest(BaseModel):
    guid: Annotated[str, StringConstraints(max_length=100)]
    name: str = Field(..., max_length=100)
    type: Optional[GroupType] = GroupType.PRIVATE
    password: Optional[str] = None
    icon: Optional[HttpUrl] = None
    description: Optional[Annotated[str, StringConstraints(max_length=255)]] = None
    metadata: Optional[GroupMetadata] = None
    owner: Optional[str] = None
    tags: Optional[list[str]] = Field(None, max_length=25)
    members: Optional[MemberScopes] = None

    @model_validator(mode='after')
    def password_required_if_private(self):
        type_ = self.type
        password = self.password
        if type_ == 'password' and not password:
            raise ValueError('Password required for a password-protected group.')
        return self
