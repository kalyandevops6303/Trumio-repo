from pydantic import constr, validator

from app.server.models.generic import BaseModel


class CreateTagsRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)
    star: int

    @validator('star')
    def validate_star(cls, star):
        if star < 1 or star > 5:
            raise ValueError('Star should be between 1 and 5')
        return star


class UpdateTagsRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)
    star: int

    @validator('star')
    def validate_star(cls, star):
        if star < 1 or star > 5:
            raise ValueError('Star should be between 1 and 5')
        return star


class UpdateTagsDB(BaseModel):
    name: str
    star: int


class CreateTagsDB(BaseModel):
    name: str
    star: int
