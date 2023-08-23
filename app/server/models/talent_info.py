from typing import Optional

from fastapi import HTTPException, status
from pydantic import Field, constr, validator

from app.server.models.generic import BaseModel
from app.server.models.users_availability import UsersAvailabilityUpdate


class CurrentResidency(BaseModel):
    country: str = ''  # id
    state: str = ''  # id
    city: str = ''  # id
    street_address: str = ''
    house_number: str = ''
    zip_code: str = ''


class CurrentResidencyUpdateRequest(BaseModel):
    country: constr(min_length=24, max_length=24)
    state: constr(min_length=24, max_length=24)
    city: constr(min_length=24, max_length=24)
    street_address: Optional[str]
    house_number: Optional[str]
    zip_code: Optional[str]


class Expertise(BaseModel):
    skills: list[str] = []
    tools: list[str] = []
    certificates: list[str] = []


class ExpertiseUpdateRequest(BaseModel):
    skills: list[constr(min_length=24, max_length=24)] = Field(..., min_items=5, max_items=5)
    tools: Optional[list[constr(min_length=24, max_length=24)]]
    certificates: Optional[list[constr(min_length=24, max_length=24)]]

    @validator('tools')
    def validate_tools(cls, tools):
        if isinstance(tools, list) and len(tools) != 5:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Tools must contain exactly 5 items')
        return tools

    @validator('certificates')
    def validate_certificates(cls, certificates):
        if isinstance(certificates, list) and len(certificates) != 5:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Certificates must contain exactly 5 items')
        return certificates


class EducationInstituteRequest(BaseModel):
    institution: constr(min_length=24, max_length=24)
    education: constr(min_length=24, max_length=24)


class EducationInstitute(BaseModel):
    institution: str
    education: str


class SocialLinks(BaseModel):
    platform: str
    url: str


class TalentInfoCreateRequest(BaseModel):
    first_name: constr(min_length=3, max_length=25)
    last_name: constr(min_length=3, max_length=25)
    image_uri: Optional[str]
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class TalentInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=3, max_length=25)]
    last_name: Optional[constr(min_length=3, max_length=25)]
    image_uri: Optional[str]
    tagline: Optional[str]
    role: Optional[constr(min_length=24, max_length=24)]
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidencyUpdateRequest]
    expertise: Optional[ExpertiseUpdateRequest]
    languages_speak: Optional[list[constr(min_length=24, max_length=24)]]
    languages_write: Optional[list[constr(min_length=24, max_length=24)]]
    languages_read: Optional[list[constr(min_length=24, max_length=24)]]
    educational_institute: Optional[list[EducationInstituteRequest]]
    currency_preference: Optional[constr(min_length=24, max_length=24)]
    hourly_rate: Optional[float]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
    availability: Optional[UsersAvailabilityUpdate]
    rating: Optional[float]
    projects_worked_on_count: Optional[int]
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class TalentInfoCreateDB(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    image_uri: str = ''
    tagline: str = ''
    professional_intro: str = ''
    role: str = ''
    current_residency: CurrentResidency = CurrentResidency()
    expertise: Expertise = Expertise()
    languages_speak: list[str] = []
    languages_write: list[str] = []
    languages_read: list[str] = []
    educational_institute: list[EducationInstitute] = []
    currency_preference: str = ''
    hourly_rate: float = 0.0
    work_experience: int = 0
    social_links: list[SocialLinks] = []
    rating: float = 0.0
    projects_worked_on_count: int = 0


class TalentInfoUpdateDB(BaseModel):
    first_name: Optional[str]
    last_name: Optional[str]
    image_uri: Optional[str]
    tagline: Optional[str]
    role: Optional[str]
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidency]
    expertise: Optional[Expertise]
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: Optional[list[EducationInstitute]]
    currency_preference: Optional[str]
    hourly_rate: Optional[float]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
    rating: Optional[float]
    projects_worked_on_count: Optional[int]
