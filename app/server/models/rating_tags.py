from typing import Annotated

from pydantic import Field, StringConstraints

from app.server.models.generic import BaseModel
from app.server.static.enums import Entity


class CreateTagsRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]
    star: Annotated[int, Field(ge=1, le=5, description='Rating must be between 1 and 5 stars')]
    tag_for: Entity


class UpdateTagsRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]
    star: Annotated[int, Field(ge=1, le=5, description='Rating must be between 1 and 5 stars')]
    tag_for: Entity


class UpdateTagsDB(BaseModel):
    name: str
    star: int
    tag_for: Entity


class CreateTagsDB(BaseModel):
    name: str
    star: int
    tag_for: Entity
