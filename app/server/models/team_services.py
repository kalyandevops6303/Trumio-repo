from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class ServiceCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class ServiceUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class ServiceUpdateDB(BaseModel):
    name: str


class ServiceCreateDB(BaseModel):
    name: str
