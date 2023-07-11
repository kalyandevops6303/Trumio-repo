from typing import Optional

from pydantic import constr

from app.server.models.generic import BaseModel
from app.server.models.users_availability import UsersAvailabilityUpdateDB


class CurrentResidency(BaseModel):
    country: str = ''  # id
    state: str = ''  # id
    city: str = ''  # id
    street_address: Optional[str] = ''
    house_number: Optional[str] = ''
    zip_code: Optional[str] = ''


class CurrentResidencyUpdateRequest(BaseModel):
    country: str
    state: str
    city: str
    street_address: Optional[str]
    house_number: Optional[str]
    zip_code: Optional[str]


class Expertise(BaseModel):
    skills: list[str] = []
    tools: list[str] = []
    certificates: list[str] = []


class ExpertiseUpdateRequest(BaseModel):
    skills: list[str]
    tools: Optional[list[str]]
    certificates: Optional[list[str]]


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


class TalentInfoUpdateOnboardingDB(BaseModel):
    tagline: str
    professional_intro: str
    role: str
    current_residency: CurrentResidency
    educational_institute: list[EducationInstitute]
    expertise: Expertise
    currency_preference: str
    hourly_rate: float
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]


class TalentInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=3, max_length=25)]
    last_name: Optional[constr(min_length=3, max_length=25)]
    image_uri: Optional[str]
    tagline: Optional[str]
    role: Optional[str]
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidencyUpdateRequest]
    expertise: Optional[ExpertiseUpdateRequest]
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: Optional[list[EducationInstitute]]
    currency_preference: Optional[str]
    hourly_rate: Optional[float]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
    availability: Optional[UsersAvailabilityUpdateDB]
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
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidency]
    expertise: Optional[ExpertiseUpdateRequest]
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
