from typing import Any

from app.server.models.generic import BaseModel
from app.server.static.enums import Role


class UserTokensCreateSocialRequest(BaseModel):
    id_token: str
    user_type: Role


class UserTokensCreateDB(BaseModel):
    user_id: str
    access_token: str
    refresh_token: str
    access_token_expires: int
    refresh_token_expires: int
    user_type: Role
    metadata: dict[str, Any]
