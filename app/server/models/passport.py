from typing import Annotated

from pydantic import Field, StringConstraints

from app.server.models.generic import BaseModel
from app.server.static.enums import Role
from app.server.utils.schema_util import ObjectId


class PassportCreateRequest(BaseModel):
    password: Annotated[str, StringConstraints(min_length=5, max_length=30, strip_whitespace=True)] = Field(description='Password of the user', examples=['password123'])


class PassportCreateDB(BaseModel):
    user_id: ObjectId
    password: str
    user_type: Role
    version: str = 'v2'


class PassportUpdateDB(BaseModel):
    user_id: ObjectId
    password: str
    version: str = 'v2'


class PassportUpdateRequest(BaseModel):
    user_id: ObjectId
    password: str


# NOTE: need to discuss use of otp instead of temp password for reset
class PassportTempCreateDB(BaseModel):
    user_id: ObjectId
    password: str
    user_type: Role
    is_used: bool = False
    expiry: int
