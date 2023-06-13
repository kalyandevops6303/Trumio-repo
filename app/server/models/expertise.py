from pydantic import constr

from app.server.models.generic import BaseModel


class SkillsCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class SkillsUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class SkillsUpdateDB(BaseModel):
    name: str


class SkillsCreateDB(BaseModel):
    name: str


class ToolsCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class ToolsUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=70, strip_whitespace=True)


class ToolsUpdateDB(BaseModel):
    name: str


class ToolsCreateDB(BaseModel):
    name: str


class CertificateCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=120, strip_whitespace=True)


class CertificateUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=120, strip_whitespace=True)


class CertificateUpdateDB(BaseModel):
    name: str


class CertificateCreateDB(BaseModel):
    name: str
