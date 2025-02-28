from typing import Any, Optional

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class UserTokensCreateSocialRequest(BaseModel):
    id_token: str
    user_type: Optional[enums.Role] = None


class UserTokensCreateDB(BaseModel):
    user_id: ObjectId
    user_type: enums.Role
    metadata: dict[str, Any]
    access_token: str = ''
    refresh_token: str = ''
    access_token_expires: int = ''
    refresh_token_expires: int = ''
    token_type: Optional[str] = None


# For creating a new token instance in REQUEST_TOKENS collections
class RequestTokenCreateDB(BaseModel):
    user_id: ObjectId
    user_type: enums.Role
    token: str
    token_type: enums.TokenType
    is_used: bool = False
    metadata: dict[str, Any] = {}
