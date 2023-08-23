from typing import Optional

from fastapi import HTTPException, status
from pydantic import Field, constr, validator

from app.server.models.generic import BaseModel
from app.server.models.talent_info import CurrentResidency, CurrentResidencyUpdateRequest, EducationInstitute, EducationInstituteRequest, SocialLinks
from app.server.models.users_availability import UsersAvailabilityUpdate
from app.server.static.enums import CompanyStrength


class Interest(BaseModel):
    skills: list[str] = []
    tools: list[str] = []
    area: str = ''


class InterestUpdateRequest(BaseModel):
    skills: list[constr(min_length=24, max_length=24)] = Field(..., min_items=5, max_items=5)
    tools: Optional[list[constr(min_length=24, max_length=24)]]
    area: Optional[constr(min_length=24, max_length=24)]

    @validator('tools')
    def validate_tools(cls, tools):
        if isinstance(tools, list) and len(tools) != 5:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Tools must contain exactly 5 items')
        return tools


class ClientInfoCreateRequest(BaseModel):
    first_name: constr(min_length=3, max_length=25)
    last_name: constr(min_length=3, max_length=25)
    image_uri: Optional[str]
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class ClientInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=3, max_length=25)]
    last_name: Optional[constr(min_length=3, max_length=25)]
    image_uri: Optional[str]
    company_name: Optional[str]
    company_logo: Optional[str]
    educational_institute: Optional[list[EducationInstituteRequest]]
    title: Optional[str]
    company_tagline: Optional[str]
    company_industry: Optional[constr(min_length=24, max_length=24)]
    company_strength: Optional[CompanyStrength]
    office_address: Optional[CurrentResidencyUpdateRequest]
    social_links: Optional[list[SocialLinks]]
    project_area_of_interest: Optional[InterestUpdateRequest]
    currency_preference: Optional[str]
    availability: Optional[UsersAvailabilityUpdate]
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class ClientInfoCreateDB(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    image_uri: str = ''  # optional string
    company_logo: str = ''
    company_name: str = ''
    educational_institute: list[EducationInstitute] = []
    title: str = ''
    company_tagline: str = ''
    company_industry: str = ''
    company_strength: CompanyStrength = CompanyStrength.NONE
    office_address: CurrentResidency = CurrentResidency()
    social_links: list[SocialLinks] = []
    project_area_of_interest: Interest = Interest()
    currency_preference: str = ''
    rating: int = 0
    projects_listed_count: int = 0


class ClientInfoUpdateDB(BaseModel):
    first_name: Optional[str]
    last_name: Optional[str]
    image_uri: Optional[str]
    company_name: Optional[str]
    company_logo: Optional[str]
    educational_institute: Optional[list[EducationInstitute]]
    title: Optional[str]
    company_tagline: Optional[str]
    company_industry: Optional[str]
    company_strength: Optional[CompanyStrength]
    office_address: Optional[CurrentResidency]
    social_links: Optional[list[SocialLinks]]
    project_area_of_interest: Optional[Interest]
    currency_preference: Optional[str]
