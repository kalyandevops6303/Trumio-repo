from app.server.models.generic import BaseModel
from app.server.static.enums import Role


class PassportCreateDB(BaseModel):
    user_id: str
    password: str
    user_type: Role


class PassportTempCreateDB(BaseModel):
    user_id: str
    password: str
    user_type: Role
    is_used: bool = False
    expiry: int
