from typing import Optional

from pydantic import constr

from app.server.models.generic import BaseModel


class CountryCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=50, strip_whitespace=True)
    dail_code: constr(min_length=1, max_length=20, strip_whitespace=True)
    code: constr(min_length=1, max_length=7, strip_whitespace=True)
    latitude: Optional[str] = ''
    longitude: Optional[str] = ''


class CountryUpdateRequest(BaseModel):
    id: str
    name: Optional[constr(min_length=3, max_length=50, strip_whitespace=True)]
    dail_code: Optional[constr(min_length=1, max_length=20, strip_whitespace=True)]
    code: Optional[constr(min_length=1, max_length=7, strip_whitespace=True)]


class CountryBatchCreateRequest(BaseModel):
    countries: list[CountryCreateRequest]


class StateCreateRequest(BaseModel):
    country_name: str
    name: constr(min_length=3, max_length=30, strip_whitespace=True)


class StateUpdateRequest(BaseModel):
    id: str
    name: Optional[constr(min_length=3, max_length=30, strip_whitespace=True)]


class StateBatchCreateRequest(BaseModel):
    states: list[StateCreateRequest]


class CityCreateRequest(BaseModel):
    state_name: str
    name: constr(min_length=3, max_length=30, strip_whitespace=True)


class CityUpdateRequest(BaseModel):
    id: str
    name: Optional[constr(min_length=3, max_length=30, strip_whitespace=True)]


class CityBatchCreateRequest(BaseModel):
    cities: list[CityCreateRequest]


class CountryCreateDB(BaseModel):
    name: str
    dail_code: str
    code: str
    latitude: Optional[str] = ''
    longitude: Optional[str] = ''


class CountryUpdateDB(BaseModel):
    name: Optional[str]
    dail_code: Optional[str]
    code: Optional[str]
    latitude: Optional[str] = ''
    longitude: Optional[str] = ''


class StateCreateDB(BaseModel):
    country_name: str
    name: str


class StateUpdateDB(BaseModel):
    country_id: Optional[str]
    name: Optional[str]


class CityCreateDB(BaseModel):
    state_name: str
    name: str


class CityUpdateDB(BaseModel):
    state_name: Optional[str]
    name: Optional[str]
