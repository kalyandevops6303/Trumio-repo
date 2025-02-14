from typing import Annotated

from pydantic import StringConstraints, field_validator

from app.server.models.generic import BaseModel
from app.server.static.enums import Entity


class CreateTagsRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]
    star: int
    tag_for: Entity

    @field_validator('star')
    @classmethod
    def validate_star(cls, star):
        if star < 1 or star > 5:
            raise ValueError('Star should be between 1 and 5')
        return star


class UpdateTagsRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]
    star: int
    tag_for: Entity

    @field_validator('star')
    @classmethod
    def validate_star(cls, star):
        if star < 1 or star > 5:
            raise ValueError('Star should be between 1 and 5')
        return star


class UpdateTagsDB(BaseModel):
    name: str
    star: int
    tag_for: Entity


class CreateTagsDB(BaseModel):
    name: str
    star: int
    tag_for: Entity
