from typing import Optional

from pydantic import EmailStr, constr

from app.server.models.generic import BaseModel
from app.server.models.users_availability import UsersAvailabilityUpdateDB
from app.server.static.enums import Currency


class CurrentResidency(BaseModel):
    country: Optional[str] = ''  # id
    state: Optional[str] = ''  # id
    city: Optional[str] = ''  # id
    street_address: Optional[str] = ''
    house_number: Optional[str] = ''
    zip_code: Optional[str] = ''


class Expertise(BaseModel):
    skills: list[str] = []
    tools: Optional[list[str]] = []
    certificates: Optional[list[str]] = []


class SocialLinks(BaseModel):
    platform: str
    url: str


class TalentInfoCreateRequest(BaseModel):
    first_name: constr(min_length=3, max_length=25, strip_whitespace=True)
    last_name: constr(min_length=3, max_length=25, strip_whitespace=True)
    image_uri: Optional[str]


class TalentInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=3, max_length=25, strip_whitespace=True)]
    last_name: Optional[constr(min_length=3, max_length=25, strip_whitespace=True)]
    image_uri: Optional[str]
    tagline: Optional[str]
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidency]
    expertise: Optional[Expertise]
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: Optional[list[str]]
    currency_preference: Optional[Currency]
    hourly_rate: Optional[float]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
    availability: Optional[UsersAvailabilityUpdateDB]
    rating: Optional[float]
    projects_worked_on_count: Optional[int]


class TalentInfoCreateDB(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    email: EmailStr
    image_uri: Optional[str] = ''
    tagline: Optional[str] = ''
    professional_intro: Optional[str] = ''
    role: Optional[str] = ''
    current_residency: CurrentResidency = CurrentResidency()
    expertise: Expertise = Expertise()
    languages_speak: Optional[list[str]] = []
    languages_write: Optional[list[str]] = []
    languages_read: Optional[list[str]] = []
    educational_institute: list[str] = []
    currency_preference: Currency = Currency.USD
    hourly_rate: float = 0.0
    work_experience: Optional[int] = []
    social_links: Optional[list[SocialLinks]] = []
    rating: float = 0.0
    projects_worked_on_count: int = 0


class TalentInfoUpdateDB(BaseModel):
    first_name: Optional[str]
    last_name: Optional[str]
    image_uri: Optional[str]
    tagline: Optional[str]
    professional_intro: Optional[str]
    current_residency: Optional[CurrentResidency]
    expertise: Optional[Expertise]
    languages_speak: Optional[list[str]]
    languages_write: Optional[list[str]]
    languages_read: Optional[list[str]]
    educational_institute: Optional[list[str]]
    currency_preference: Optional[Currency]
    hourly_rate: Optional[float]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
    rating: Optional[float]
    projects_worked_on_count: Optional[int]
