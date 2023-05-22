from app.server.models.generic import BaseModel
from app.server.static.enums import Role


class PassportCreateRequest(BaseModel):
    password: str


class PassportCreateDB(BaseModel):
    user_id: str
    password: str
    user_type: Role


class PassportUpdateDB(BaseModel):
    user_id: str
    password: str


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
