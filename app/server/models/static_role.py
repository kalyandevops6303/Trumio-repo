from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class CreateRoleRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class UpdateRoleRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class UpdateRoleDB(BaseModel):
    name: str


class CreateRoleDB(BaseModel):
    name: str
