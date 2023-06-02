from typing import Optional

from pydantic import constr

from app.server.models.generic import BaseModel


class CurrencyCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=50, strip_whitespace=True)
    code: constr(min_length=3, max_length=10, strip_whitespace=True)


class CurrencyUpdateRequest(BaseModel):
    id: str
    name: Optional[constr(min_length=3, max_length=50, strip_whitespace=True)]
    code: Optional[constr(min_length=3, max_length=10, strip_whitespace=True)]


class CurrencyUpdateDB(BaseModel):
    name: Optional[str]
    code: Optional[str]


class CurrencyCreateDB(BaseModel):
    name: str
    code: str
