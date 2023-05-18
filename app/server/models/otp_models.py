from app.server.models.generic import BaseModel


class EmailOtpCreateDB(BaseModel):
    email: str
    code: str
    is_used: bool = False
    expiry: int


class PhoneOtpCreateDB(BaseModel):
    country_code: str
    phone: str
    code: str
    is_used: bool = False
    expiry: int
