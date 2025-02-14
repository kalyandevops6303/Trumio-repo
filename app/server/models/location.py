from typing import Annotated, Optional

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class CountryCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]
    dial_code: Annotated[str, StringConstraints(min_length=1, max_length=20, strip_whitespace=True)]
    code: Annotated[str, StringConstraints(min_length=1, max_length=7, strip_whitespace=True)]
    latitude: Optional[str] = ''
    longitude: Optional[str] = ''


class CountryUpdateRequest(BaseModel):
    name: Optional[Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]] = None
    dial_code: Optional[Annotated[str, StringConstraints(min_length=1, max_length=20, strip_whitespace=True)]] = None
    code: Optional[Annotated[str, StringConstraints(min_length=1, max_length=7, strip_whitespace=True)]] = None


class CountryBatchCreateRequest(BaseModel):
    countries: list[CountryCreateRequest]


class StateCreateRequest(BaseModel):
    country_id: str
    name: Annotated[str, StringConstraints(min_length=1, max_length=70, strip_whitespace=True)]


class StateUpdateRequest(BaseModel):
    country_id: Optional[str] = None
    name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=70, strip_whitespace=True)]] = None


class StateBatchCreateRequest(BaseModel):
    states: list[StateCreateRequest]


class CityCreateRequest(BaseModel):
    country_id: str
    state_id: str
    name: Annotated[str, StringConstraints(min_length=1, max_length=100, strip_whitespace=True)]


class CityUpdateRequest(BaseModel):
    country_id: Optional[str] = None
    state_id: Optional[str] = None
    name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=100, strip_whitespace=True)]] = None


class CityBatchCreateRequest(BaseModel):
    cities: list[CityCreateRequest]


class CountryCreateDB(BaseModel):
    name: str
    dial_code: str
    code: str
    latitude: Optional[str] = ''
    longitude: Optional[str] = ''


class CountryUpdateDB(BaseModel):
    name: Optional[str] = None
    dial_code: Optional[str] = None
    code: Optional[str] = None
    latitude: Optional[str] = ''
    longitude: Optional[str] = ''


class StateCreateDB(BaseModel):
    country_id: str
    name: str


class StateUpdateDB(BaseModel):
    country_id: Optional[str] = None
    name: Optional[str] = None


class CityCreateDB(BaseModel):
    country_id: str
    state_id: str
    name: str


class CityUpdateDB(BaseModel):
    country_id: Optional[str] = None
    state_id: Optional[str] = None
    name: Optional[str] = None
