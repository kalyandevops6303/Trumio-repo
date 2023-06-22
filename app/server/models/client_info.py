from typing import Optional

from pydantic import constr, validator

from app.server.models import model_validators
from app.server.models.generic import BaseModel
from app.server.models.talent_info import CurrentResidency, EducationInstitute, SocialLinks
from app.server.models.users_availability import UsersAvailabilityUpdate
from app.server.static.enums import CompanyStrength


class Interest(BaseModel):
    skills: list[str]
    tools: Optional[list[str]] = []
    area: Optional[str] = ''


class ClientInfoCreateRequest(BaseModel):
    first_name: constr(min_length=3, max_length=25, strip_whitespace=True)
    last_name: constr(min_length=3, max_length=25, strip_whitespace=True)
    image_uri: Optional[str]
    _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class ClientInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=3, max_length=25, strip_whitespace=True)]
    last_name: Optional[constr(min_length=3, max_length=25, strip_whitespace=True)]
    image_uri: Optional[str]
    company_name: Optional[str]
    educational_institute: Optional[list[EducationInstitute]]
    title: Optional[str]
    company_tagline: Optional[str]
    company_industry: Optional[str]
    company_strength: Optional[CompanyStrength]
    office_address: Optional[CurrentResidency]
    social_links: Optional[list[SocialLinks]]
    project_area_of_interest: Optional[Interest]
    currency_preference: Optional[str]
    availability: Optional[UsersAvailabilityUpdate]
    _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class ClientInfoCreateDB(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    image_uri: Optional[str] = ''  # optional string
    company_name: Optional[str] = ''
    educational_institute: Optional[list[EducationInstitute]] = []
    title: Optional[str] = ''
    company_tagline: Optional[str] = ''
    company_industry: Optional[str] = ''
    company_strength: CompanyStrength = CompanyStrength.UPTO_HUNDRED
    office_address: Optional[CurrentResidency] = ''
    social_links: list[SocialLinks] = []
    project_area_of_interest: Interest = Interest
    currency_preference: str = ''
    rating: int = 0
    projects_listed_count: int = 0


class ClientInfoOnboardingDB(BaseModel):
    image_uri: Optional[str]
    company_name: str
    title: str
    company_tagline: str
    company_industry: str
    office_address: CurrentResidency
    company_strength: Optional[CompanyStrength]
    educational_institute: list[EducationInstitute]
    social_links: Optional[list[SocialLinks]]
    project_area_of_interest: Interest
    currency_preference: str


class ClientInfoUpdateDB(BaseModel):
    first_name: Optional[str]
    last_name: Optional[str]
    image_uri: Optional[str]
    company_name: Optional[str]
    educational_institute: Optional[list[EducationInstitute]] = []
    title: Optional[str]
    company_tagline: Optional[str]
    company_industry: Optional[str]
    company_strength: Optional[CompanyStrength]
    office_address: Optional[CurrentResidency]
    social_links: Optional[list[SocialLinks]]
    project_area_of_interest: Optional[Interest]
    currency_preference: Optional[str]
