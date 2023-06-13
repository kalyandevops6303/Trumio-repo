from pydantic import constr

from app.server.models.generic import BaseModel


class CompanyIndustryCreateRequest(BaseModel):
    name: constr(min_length=3, max_length=50, strip_whitespace=True)


class CompanyIndustryUpdateRequest(BaseModel):
    id: str
    name: constr(min_length=3, max_length=50, strip_whitespace=True)


class CompanyIndustryCreateDB(BaseModel):
    name: str


class CompanyIndustryUpdateDB(BaseModel):
    name: str
