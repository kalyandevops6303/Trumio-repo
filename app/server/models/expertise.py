from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class SkillsCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class SkillsUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class SkillsUpdateDB(BaseModel):
    name: str


class SkillsCreateDB(BaseModel):
    name: str


class ToolsCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class ToolsUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=70, strip_whitespace=True)]


class ToolsUpdateDB(BaseModel):
    name: str


class ToolsCreateDB(BaseModel):
    name: str


class CertificateCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=120, strip_whitespace=True)]


class CertificateUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=120, strip_whitespace=True)]


class CertificateUpdateDB(BaseModel):
    name: str


class CertificateCreateDB(BaseModel):
    name: str
