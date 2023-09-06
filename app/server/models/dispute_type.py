from pydantic import constr

from app.server.models.generic import BaseModel


class DisputeTypeCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class DisputeTypeUpdateRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class DisputeTypeUpdateDB(BaseModel):
    name: str


class DisputeTypeCreateDB(BaseModel):
    name: str
