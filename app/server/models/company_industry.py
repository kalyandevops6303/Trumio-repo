from typing import Annotated

from pydantic import StringConstraints

from app.server.models.generic import BaseModel


class CompanyIndustryCreateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]


class CompanyIndustryUpdateRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=3, max_length=50, strip_whitespace=True)]


class CompanyIndustryCreateDB(BaseModel):
    name: str


class CompanyIndustryUpdateDB(BaseModel):
    name: str
