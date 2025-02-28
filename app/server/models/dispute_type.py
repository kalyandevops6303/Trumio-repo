from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class DisputeTypeCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class DisputeTypeUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class DisputeTypeUpdateDB(BaseModel):
    name: str


class DisputeTypeCreateDB(BaseModel):
    name: str
