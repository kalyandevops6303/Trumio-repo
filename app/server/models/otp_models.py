from app.server.models.generic import BaseModel
from app.server.static.enums import Role


class EmailOtpCreateDB(BaseModel):
    email: str
    code: str
    is_used: bool = False
    expiry: int
    user_type: Role


class PhoneOtpCreateRequest(BaseModel):
    country_code: str
    phone: str


class PhoneOtpVerifyRequest(BaseModel):
    country_code: str
    phone: str
    code: str
    iso_code: str
    country_name: str


class PhoneOtpCreateDB(BaseModel):
    country_code: str
    phone: str
    code: str
    is_used: bool = False
    expiry: int
    user_id: str
    user_type: Role
