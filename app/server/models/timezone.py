from typing import Annotated, Optional

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class TimezoneCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=30, strip_whitespace=True)]
    offset: int
    offset_name: Annotated[str, StringConstraints(min_length=3, max_length=20, strip_whitespace=True)]
    abbreviation: Annotated[str, StringConstraints(min_length=3, max_length=10, strip_whitespace=True)]


class TimezoneUpdateRequest(BaseModel):
    name: Optional[Annotated[str, StringConstraints(min_length=3, max_length=30, strip_whitespace=True)]] = None
    offset: Optional[int] = None
    offset_name: Optional[Annotated[str, StringConstraints(min_length=3, max_length=20, strip_whitespace=True)]] = None
    abbreviation: Optional[Annotated[str, StringConstraints(min_length=3, max_length=10, strip_whitespace=True)]] = None


class TimezoneUpdateDB(BaseModel):
    name: Optional[str] = None
    offset: Optional[int] = None
    offset_name: Optional[str] = None
    abbreviation: Optional[str] = None


class TimezoneCreateDB(BaseModel):
    name: str
    offset: int
    offset_name: str
    abbreviation: str
