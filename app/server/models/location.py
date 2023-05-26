from typing import Optional

from pydantic import constr

from app.server.models.generic import BaseModel


class CountryCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=30, strip_whitespace=True)
    dail_code: constr(min_length=1, max_length=5, strip_whitespace=True)
    code: constr(min_length=1, max_length=7, strip_whitespace=True)


class CountryUpdateRequest(BaseModel):
    id: str
    name: Optional[constr(min_length=3, max_length=30, strip_whitespace=True)]
    dail_code: Optional[constr(min_length=1, max_length=5, strip_whitespace=True)]
    code: Optional[constr(min_length=1, max_length=7, strip_whitespace=True)]


class CountryBatchCreateRequest(BaseModel):
    countries: list[CountryCreateRequest]


class StateCreateRequest(BaseModel):
    country_id: str
    name: constr(min_length=3, max_length=30, strip_whitespace=True)


class StateUpdateRequest(BaseModel):
    id: str
    country_id: Optional[str]
    name: Optional[constr(min_length=3, max_length=30, strip_whitespace=True)]


class StateBatchCreateRequest(BaseModel):
    states: list[StateCreateRequest]


class CityCreateRequest(BaseModel):
    state_id: str
    name: constr(min_length=3, max_length=30, strip_whitespace=True)


class CityUpdateRequest(BaseModel):
    id: str
    state_id: Optional[str]
    name: Optional[constr(min_length=3, max_length=30, strip_whitespace=True)]


class CityBatchCreateRequest(BaseModel):
    cities: list[CityCreateRequest]


class CountryCreateDB(BaseModel):
    name: str
    dail_code: str
    code: str


class CountryUpdateDB(BaseModel):
    name: Optional[str]
    dail_code: Optional[str]
    code: Optional[str]


class StateCreateDB(BaseModel):
    country_id: str
    name: str


class StateUpdateDB(BaseModel):
    country_id: Optional[str]
    name: Optional[str]


class CityCreateDB(BaseModel):
    state_id: str
    name: str


class CityUpdateDB(BaseModel):
    state_id: Optional[str]
    name: Optional[str]
