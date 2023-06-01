from typing import Optional

from pydantic import constr

from app.server.models.generic import BaseModel


class TimezoneCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=30, strip_whitespace=True)
    offset: int
    offset_name: constr(min_length=3, max_length=20, strip_whitespace=True)
    abbreviation: constr(min_length=3, max_length=10, strip_whitespace=True)


class TimezoneUpdateRequest(BaseModel):
    id: str
    name: Optional[constr(min_length=3, max_length=30, strip_whitespace=True)]
    offset: Optional[int]
    offset_name: Optional[constr(min_length=3, max_length=20, strip_whitespace=True)]
    abbreviation: Optional[constr(min_length=3, max_length=10, strip_whitespace=True)]


class TimezoneUpdateDB(BaseModel):
    name: Optional[str]
    offset: Optional[int]
    offset_name: Optional[str]
    abbreviation: Optional[str]


class TimezoneCreateDB(BaseModel):
    name: str
    offset: int
    offset_name: str
    abbreviation: str
