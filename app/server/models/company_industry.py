from pydantic import constr

from app.server.models.generic import BaseModel


class CompanyIndustryCreateRequest(BaseModel):
    industry: constr(min_length=3, max_length=50, strip_whitespace=True)


class CompanyIndustryUpdateRequest(BaseModel):
    id: str
    industry: constr(min_length=3, max_length=50, strip_whitespace=True)


class CompanyIndustryCreateDB(BaseModel):
    industry: str


class CompanyIndustryUpdateDB(BaseModel):
    industry: str
