from pydantic import constr

from app.server.models.generic import BaseModel


class ProjectAreaCreateRequest(BaseModel):
    area: constr(min_length=3, max_length=50, strip_whitespace=True)


class ProjectAreaUpdateRequest(BaseModel):
    id: str
    area: constr(min_length=3, max_length=50, strip_whitespace=True)


class ProjectAreaCreateDB(BaseModel):
    area: str


class ProjectAreaUpdateDB(BaseModel):
    area: str
