from typing import Any, Optional

from app.server.models.generic import BaseModel
from app.server.static.enums import Role


class UserTokensCreateSocialRequest(BaseModel):
    id_token: str
    user_type: Role


class UserTokensCreateDB(BaseModel):
    user_id: str
    user_type: Role
    metadata: dict[str, Any]
    access_token: Optional[str]
    refresh_token: Optional[str]
    reset_password_token: Optional[str]
    access_token_expires: Optional[int]
    refresh_token_expires: Optional[int]
    reset_password_token_expires: Optional[int]
