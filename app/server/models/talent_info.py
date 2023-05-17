from typing import Optional

from app.server.models.generic import BaseModel
from app.server.static.enums import Currency


class CurrentResidency(BaseModel):
    country: str  # id
    state: str  # id
    city: str  # id
    street_address: Optional[str]
    house_number: Optional[str]
    zip_code: Optional[str]


class Expertise(BaseModel):
    skills: list[str]
    tools: Optional[list[str]]
    certificates: Optional[list[str]]


class EducationalInstitute(BaseModel):
    institute: str
    education: str


class SocialLinks(BaseModel):
    platform: str
    url: str


class TalentInfoCreateRequest(BaseModel):
    image_uri: Optional[str]
    tagline: str
    professional_intro: str
    role: str
    current_residency: CurrentResidency
    expertise: Expertise
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: list[EducationalInstitute]
    currency_preference: Currency
    hourly_rate: float
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]


class TalentInfoUpdateRequest(BaseModel):
    image_uri: Optional[str]
    tagline: Optional[str]
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidency]
    expertise: Optional[Expertise]
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: Optional[list[EducationalInstitute]]
    currency_preference: Optional[Currency]
    hourly_rate: Optional[float]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]


class TalentInfoCreateDB(BaseModel):
    user_id: str
    image_uri: str
    tagline: str
    professional_intro: str
    role: str
    current_residency: CurrentResidency
    expertise: Expertise
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: list[EducationalInstitute]
    currency_preference: Currency
    hourly_rate: float
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]


class TalentInfoUpdateDB(BaseModel):
    image_uri: Optional[str]
    tagline: Optional[str]
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidency]
    expertise: Optional[Expertise]
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: Optional[list[EducationalInstitute]]
    currency_preference: Optional[Currency]
    hourly_rate: Optional[float]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
