from pydantic import constr

from app.server.models.generic import BaseModel


class LanguageCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=50, strip_whitespace=True)


class LanguageUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=50, strip_whitespace=True)


class LanguageCreateDB(BaseModel):
    name: str


class LanguageUpdateDB(BaseModel):
    name: str
