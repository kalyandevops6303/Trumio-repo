from typing import Optional

from pydantic import EmailStr, constr

from app.server.models.generic import BaseModel
from app.server.models.talent_info import CurrentResidency, SocialLinks
from app.server.models.users_availability import UsersAvailabilityUpdate
from app.server.static.enums import CompanyStrength, Currency


class Interest(BaseModel):
    skills: list[str] = []
    tools: Optional[list[str]] = []
    area: Optional[list[str]] = []


class ClientInfoCreateRequest(BaseModel):
    first_name: constr(min_length=3, max_length=25, strip_whitespace=True)
    last_name: constr(min_length=3, max_length=25, strip_whitespace=True)
    image_uri: Optional[str]


class ClientInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=3, max_length=25, strip_whitespace=True)]
    last_name: Optional[constr(min_length=3, max_length=25, strip_whitespace=True)]
    image_uri: Optional[str]
    company_name: Optional[str]
    title: Optional[str]
    company_tagline: Optional[str]
    company_industry: Optional[str]
    company_strength: Optional[CompanyStrength]
    office_address: Optional[CurrentResidency]
    social_links: Optional[list[SocialLinks]]
    project_area_of_interest: Optional[Interest]
    currency_preference: Optional[Currency]
    availability: Optional[UsersAvailabilityUpdate]


class ClientInfoCreateDB(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    email: EmailStr
    image_uri: Optional[str] = ''  # optional string
    company_name: Optional[str] = ''
    title: Optional[str] = ''
    company_tagline: Optional[str] = ''
    company_industry: Optional[str] = ''
    company_strength: CompanyStrength = CompanyStrength.UPTO_HUNDRED
    office_address: Optional[CurrentResidency]
    social_links: list[SocialLinks] = []
    project_area_of_interest: Interest = Interest()
    currency_preference: Currency = Currency.USD


class ClientInfoUpdateDB(BaseModel):
    first_name: Optional[str]
    last_name: Optional[str]
    image_uri: Optional[str]
    company_name: Optional[str]
    title: Optional[str]
    company_tagline: Optional[str]
    company_industry: Optional[str]
    company_strength: Optional[CompanyStrength]
    office_address: Optional[CurrentResidency]
    social_links: Optional[list[SocialLinks]]
    project_area_of_interest: Optional[Interest]
    currency_preference: Optional[Currency]
