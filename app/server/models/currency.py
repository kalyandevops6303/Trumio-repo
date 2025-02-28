from typing import Annotated, Optional

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class CurrencyCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]
    code: Annotated[str, StringConstraints(min_length=3, max_length=10, strip_whitespace=True)]


class CurrencyUpdateRequest(BaseModel):
    name: Optional[Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]] = None
    code: Optional[Annotated[str, StringConstraints(min_length=3, max_length=10, strip_whitespace=True)]] = None


class CurrencyUpdateDB(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None


class CurrencyCreateDB(BaseModel):
    name: str
    code: str
