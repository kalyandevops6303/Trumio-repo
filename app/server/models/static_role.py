from pydantic import constr

from app.server.models.generic import BaseModel


class CreateRoleRequest(BaseModel):
    name: constr(min_length=3, max_length=30, strip_whitespace=True)


class UpdateRoleRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=30, strip_whitespace=True)


class UpdateRoleDB(BaseModel):
    name: str


class CreateRoleDB(BaseModel):
    name: str
