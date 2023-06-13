from pydantic import constr

from app.server.models.generic import BaseModel


class ProjectAreaCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class ProjectAreaUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class ProjectAreaCreateDB(BaseModel):
    name: str


class ProjectAreaUpdateDB(BaseModel):
    name: str
