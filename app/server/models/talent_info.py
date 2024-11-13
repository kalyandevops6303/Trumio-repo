from typing import Optional

from pydantic import conint, constr, validator

from app.server.models import model_validators
from app.server.models.file_upload import Document
from app.server.models.flextern_addition_info import TalentsUpdateAdditionInfoDB
from app.server.models.generic import BaseModel
from app.server.models.users_availability import FlexternsAvailabilityUpdate, UsersAvailabilityUpdate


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
    skills: list[constr(min_length=24, max_length=24)]
    tools: Optional[list[constr(min_length=24, max_length=24)]]
    certificates: Optional[list[constr(min_length=24, max_length=24)]]

    _validate_skills = validator('skills', allow_reuse=True)(model_validators.list_validator(min_len=1, max_len=5))
    _validate_tools = validator('tools', allow_reuse=True)(model_validators.list_validator(min_len=0, max_len=5))


class EducationInstituteRequest(BaseModel):
    institution: constr(min_length=24, max_length=24)
    education: constr(min_length=24, max_length=24)


class EducationInstitute(BaseModel):
    institution: str
    education: str


class FlexternEducationInstitute(BaseModel):
    institute_email: Optional[str]
    institute_email_verify: bool = False
    institution: str = ''
    education: str = ''
    start_year: Optional[int] = 0
    grad_year: Optional[int] = 0


class FlexternEducationInstituteRequest(BaseModel):
    institute_email: Optional[str]
    institute_email_verify: bool = False
    institution: constr(min_length=24, max_length=24)
    education: constr(min_length=24, max_length=24)
    start_year: Optional[int] = 0
    grad_year: Optional[int] = 0


class SocialLinks(BaseModel):
    platform: str
    url: str


class TalentInfoCreateRequest(BaseModel):
    first_name: Optional[constr(min_length=1, max_length=25)]
    last_name: Optional[constr(min_length=1, max_length=25)]
    image_uri: Optional[str]
    org_slug_id: Optional[str] = ''
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class TalentInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=1, max_length=25)]
    last_name: Optional[constr(min_length=1, max_length=25)]
    image_uri: Optional[str]
    tagline: Optional[str]
    role: Optional[constr(min_length=24, max_length=24)]
    professional_intro: Optional[constr(max_length=500)]
    current_residency: Optional[CurrentResidencyUpdateRequest]
    expertise: Optional[ExpertiseUpdateRequest]
    languages_speak: Optional[list[constr(min_length=24, max_length=24)]]
    languages_write: Optional[list[constr(min_length=24, max_length=24)]]
    languages_read: Optional[list[constr(min_length=24, max_length=24)]]
    educational_institute: Optional[list[EducationInstituteRequest]]
    currency_preference: Optional[constr(min_length=24, max_length=24)]
    hourly_rate: Optional[float]
    work_experience: Optional[conint(ge=0, le=1188)]
    social_links: Optional[list[SocialLinks]]
    availability: Optional[UsersAvailabilityUpdate]
    additional_info: Optional[TalentsUpdateAdditionInfoDB]
    # rating: Optional[float]
    # projects_worked_on_count: Optional[int]
    resume: Optional[Document]
    org_slug_id: Optional[str]
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class FlexternInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=1, max_length=25)]
    last_name: Optional[constr(min_length=1, max_length=25)]
    image_uri: Optional[str]
    tagline: Optional[str]
    role: Optional[constr(min_length=24, max_length=24)]
    professional_intro: Optional[constr(max_length=500)]
    current_residency: Optional[CurrentResidencyUpdateRequest]
    expertise: Optional[ExpertiseUpdateRequest]
    languages_speak: Optional[list[constr(min_length=24, max_length=24)]]
    languages_write: Optional[list[constr(min_length=24, max_length=24)]]
    languages_read: Optional[list[constr(min_length=24, max_length=24)]]
    educational_institute: Optional[FlexternEducationInstituteRequest]
    currency_preference: Optional[constr(min_length=24, max_length=24)]
    hourly_rate: Optional[float]
    work_experience: Optional[conint(ge=0, le=1188)]
    social_links: Optional[list[SocialLinks]]
    availability: Optional[FlexternsAvailabilityUpdate]
    additional_info: Optional[TalentsUpdateAdditionInfoDB]
    other_educational_institutes: Optional[list[EducationInstituteRequest]]
    # rating: Optional[float]
    # projects_worked_on_count: Optional[int]
    resume: Optional[Document]
    org_slug_id: Optional[str]
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class TalentInfoCreateDB(BaseModel):
    user_id: str
    first_name: str = ''
    last_name: str = ''
    image_uri: Optional[str] = ''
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
    resume: Optional[Document] = {}
    org_slug_id: Optional[str] = ''


class FlexternTalentInfoCreateDB(BaseModel):
    user_id: str
    first_name: str = ''
    last_name: str = ''
    image_uri: Optional[str] = ''
    tagline: str = ''
    professional_intro: str = ''
    role: str = ''
    current_residency: CurrentResidency = CurrentResidency()
    expertise: Expertise = Expertise()
    languages_speak: list[str] = []
    languages_write: list[str] = []
    languages_read: list[str] = []
    educational_institute: FlexternEducationInstitute = FlexternEducationInstitute()
    currency_preference: str = ''
    hourly_rate: float = 0.0
    work_experience: int = 0
    social_links: list[SocialLinks] = []
    rating: float = 0.0
    projects_worked_on_count: int = 0
    resume: Document = {}
    org_slug_id: Optional[str] = ''
    other_educational_institutes: list[EducationInstitute] = []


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
    # rating: Optional[float]
    # projects_worked_on_count: Optional[int]
    resume: Optional[Document]
    org_slug_id: Optional[str]


class FlexternTalentInfoUpdateDB(BaseModel):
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
    educational_institute: Optional[FlexternEducationInstitute]
    work_experience: Optional[int]
    social_links: Optional[list[SocialLinks]]
    resume: Optional[Document]
    org_slug_id: Optional[str]
    other_educational_institutes: Optional[list[EducationInstitute]]
