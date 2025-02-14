from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel
from app.server.static.enums import Role


class PassportCreateRequest(BaseModel):
    password: Annotated[str, StringConstraints(min_length=5, max_length=30, strip_whitespace=True)]


class PassportCreateDB(BaseModel):
    user_id: str
    password: str
    user_type: Role
    version: str = 'v2'


class PassportUpdateDB(BaseModel):
    user_id: str
    password: str
    version: str = 'v2'


class PassportUpdateRequest(BaseModel):
    user_id: str
    password: str


# NOTE: need to discuss use of otp instead of temp password for reset
class PassportTempCreateDB(BaseModel):
    user_id: str
    password: str
    user_type: Role
    is_used: bool = False
    expiry: int
