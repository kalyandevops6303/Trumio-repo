from pydantic import constr

from app.server.models.generic import BaseModel


class InstituteCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=250, strip_whitespace=True)


class InstituteUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=250, strip_whitespace=True)


class InstituteUpdateDB(BaseModel):
    name: str


class InstituteCreateDB(BaseModel):
    name: str


class EducationCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=250, strip_whitespace=True)


class EducationUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=250, strip_whitespace=True)


class EducationUpdateDB(BaseModel):
    name: str


class EducationCreateDB(BaseModel):
    name: str
