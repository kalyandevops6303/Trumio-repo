from pydantic import constr

from app.server.models.generic import BaseModel


class TimezoneCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=10, strip_whitespace=True)


class TimezoneUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=10, strip_whitespace=True)


class TimezoneUpdateDB(BaseModel):
    name: str


class TimezoneCreateDB(BaseModel):
    name: str
