from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class ProjectAreaCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class ProjectAreaUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class ProjectAreaCreateDB(BaseModel):
    name: str


class ProjectAreaUpdateDB(BaseModel):
    name: str
