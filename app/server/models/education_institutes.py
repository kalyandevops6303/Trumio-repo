from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class InstituteCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=250, strip_whitespace=True)]


class InstituteUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=250, strip_whitespace=True)]


class InstituteUpdateDB(BaseModel):
    name: str


class InstituteCreateDB(BaseModel):
    name: str


class EducationCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=250, strip_whitespace=True)]


class EducationUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=250, strip_whitespace=True)]


class EducationUpdateDB(BaseModel):
    name: str


class EducationCreateDB(BaseModel):
    name: str
