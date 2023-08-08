from pydantic import constr

from app.server.models.generic import BaseModel


class ServiceCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class ServiceUpdateRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class ServiceUpdateDB(BaseModel):
    name: str


class ServiceCreateDB(BaseModel):
    name: str
