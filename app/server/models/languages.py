from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class LanguageCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]


class LanguageUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]


class LanguageCreateDB(BaseModel):
    name: str


class LanguageUpdateDB(BaseModel):
    name: str
