from pydantic import constr

from app.server.models.generic import BaseModel


class LanguageCreateRequest(BaseModel):
    language: constr(min_length=3, max_length=20, strip_whitespace=True)


class LanguageUpdateRequest(BaseModel):
    id: str
    language: constr(min_length=3, max_length=20, strip_whitespace=True)


class LanguageCreateDB(BaseModel):
    language: str


class LanguageUpdateDB(BaseModel):
    language: str
