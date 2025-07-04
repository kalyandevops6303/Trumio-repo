import re
from typing import Annotated, Optional

from annotated_types import Len
from pydantic import Field, StringConstraints, field_validator, model_validator

from app.server.models.file_upload import Document
from app.server.models.flextern_addition_info import TalentsUpdateAdditionInfoDB
from app.server.models.generic import BaseModel
from app.server.models.users_availability import FlexternsAvailabilityUpdate, UsersAvailabilityUpdate
from app.server.utils.schema_util import ObjectId


class CurrentResidency(BaseModel):
    country: str = ''  # id
    state: str = ''  # id
    city: str = ''  # id
    street_address: str = ''
    house_number: str = ''
    zip_code: str = ''


class CurrentResidencyUpdateRequest(BaseModel):
    country: ObjectId
    state: ObjectId
    city: ObjectId
    street_address: Optional[str] = None
    house_number: Optional[str] = None
    zip_code: Optional[str] = None


class Expertise(BaseModel):
    skills: list[str] = []
    tools: list[str] = []
    certificates: list[str] = []


class ExpertiseUpdateRequest(BaseModel):
    skills: Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=1, max_length=5)] = None
    tools: Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=0, max_length=5)] = None
    certificates: Optional[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]]] = None

    _validate_skills: Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=1, max_length=5)] = None
    _validate_tools: Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=0, max_length=5)] = None


class EducationInstituteRequest(BaseModel):
    institution: ObjectId
    education: ObjectId


class EducationInstitute(BaseModel):
    institution: str
    education: str


class FlexternEducationInstitute(BaseModel):
    institute_email: Optional[str] = None
    institute_email_verify: bool = False
    institution: str = ''
    education: str = ''
    start_year: Optional[int] = 0
    grad_year: Optional[int] = 0

    @model_validator(mode='after')
    def check_years(self) -> 'FlexternEducationInstitute':
        start_year = self.start_year
        grad_year = self.grad_year
        if start_year and grad_year and start_year > grad_year:
            raise ValueError('Start year cannot be greater than graduation year')
        return self


class SocialLinks(BaseModel):
    platform: str
    url: str


class TalentInfoCreateRequest(BaseModel):
    first_name: Annotated[str, StringConstraints(min_length=2, max_length=30)] = Field(description='First name of the user', examples=['John'])
    last_name: Annotated[str, StringConstraints(min_length=2, max_length=30)] = Field(description='Last name of the user', examples=['Doe'])
    image_uri: Optional[str] = Field(default=None, description='Image URI of the user', examples=['https://example.com/image.jpg'])
    # org_slug_id: Optional[ObjectId] = Field(default=None, description='Organization slug ID of the user', examples=['674c8739123418d7c834bf02'])
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)

    @field_validator('first_name', 'last_name')
    @classmethod
    def letters_and_underscore_only(cls, name: str) -> str:
        name = name.strip()
        if not re.fullmatch(r'^[a-zA-Z _]+$', name):
            raise ValueError('First name and last name must contain only letters, underscores or spaces')
        return name


class TalentInfoUpdateRequest(BaseModel):
    first_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = None
    last_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = None
    image_uri: Optional[str] = None
    tagline: Optional[str] = None
    role: Optional[ObjectId] = None
    professional_intro: Optional[Annotated[str, StringConstraints(max_length=500)]] = None
    current_residency: Optional[CurrentResidencyUpdateRequest] = None
    expertise: Optional[ExpertiseUpdateRequest] = None
    languages_speak: Optional[list[ObjectId]] = None
    languages_write: Optional[list[ObjectId]] = None
    languages_read: Optional[list[ObjectId]] = None
    educational_institute: Optional[list[EducationInstituteRequest]] = None
    currency_preference: Optional[ObjectId] = None
    hourly_rate: Optional[float] = None
    work_experience: Optional[Annotated[int, Field(ge=0, le=1188)]] = None
    social_links: Optional[list[SocialLinks]] = None
    availability: Optional[UsersAvailabilityUpdate] = None
    additional_info: Optional[TalentsUpdateAdditionInfoDB] = None
    # rating: Optional[float]
    # projects_worked_on_count: Optional[int]
    resume: Optional[Document] = None
    org_slug_id: Optional[ObjectId] = None
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class FlexternInfoUpdateRequest(BaseModel):
    first_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = Field(default=None, description='First name of the user', examples=['John'])
    last_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = Field(default=None, description='Last name of the user', examples=['Doe'])
    image_uri: Optional[str] = Field(default=None, description='Image URI of the user', examples=['https://example.com/image.jpg'])
    tagline: Optional[Annotated[str, StringConstraints(min_length=1, max_length=60)]] = Field(default=None, description='Tagline of the user', examples=['I am a software engineer'])
    role: Optional[ObjectId] = Field(default=None, description='Role of the user', examples=['Software Engineer'])
    professional_intro: Optional[Annotated[str, StringConstraints(min_length=200, max_length=500)]] = Field(
        default=None, description='Professional introduction of the user', examples=['I am a software engineer']
    )
    current_residency: Optional[CurrentResidencyUpdateRequest] = Field(default=None, description='Current residency of the user', examples=['India'])
    expertise: Optional[ExpertiseUpdateRequest] = Field(default=None, description='Expertise of the user', examples=['Software Engineer'])
    languages_speak: Optional[list[ObjectId]] = Field(default=None, description='Languages spoken by the user', examples=['English'])
    languages_write: Optional[list[ObjectId]] = Field(default=None, description='Languages written by the user', examples=['English'])
    languages_read: Optional[list[ObjectId]] = Field(default=None, description='Languages read by the user', examples=['English'])
    educational_institute: Optional[FlexternEducationInstitute] = Field(default=None, description='Educational institute of the user', examples=['IIT'])
    currency_preference: Optional[ObjectId] = Field(default=None, description='Currency preference of the user', examples=['USD'])
    hourly_rate: Optional[float] = Field(default=None, description='Hourly rate of the user', examples=[100])
    work_experience: Optional[Annotated[int, Field(ge=0, le=1188)]] = Field(default=None, description='Work experience of the user', examples=[10])
    social_links: Optional[list[SocialLinks]] = Field(default=None, description='Social links of the user', examples=[{'platform': 'LinkedIn', 'url': 'https://www.linkedin.com/in/john-doe'}])
    availability: Optional[FlexternsAvailabilityUpdate] = Field(default=None, description='Availability of the user', examples=['Available'])
    additional_info: Optional[TalentsUpdateAdditionInfoDB] = Field(default=None, description='Additional information of the user', examples=[{'gender': 'Male', 'country': 'India'}])
    other_educational_institutes: Optional[list[EducationInstituteRequest]] = Field(
        default=None, description='Other educational institutes of the user', examples=[{'institution': 'IIT', 'education': 'Bachelor of Technology'}]
    )
    # rating: Optional[float]
    # projects_worked_on_count: Optional[int]
    resume: Optional[Document] = Field(default=None, description='Resume of the user', examples=['https://example.com/resume.pdf'])
    org_slug_id: Optional[ObjectId] = Field(default=None, description='Organization slug ID of the user', examples=['674c8739123418d7c834bf02'])
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)

    @field_validator('first_name', 'last_name')
    @classmethod
    def letters_and_underscore_only(cls, name: str) -> str:
        name = name.strip()
        if not re.fullmatch(r'^[a-zA-Z _]+$', name):
            raise ValueError('First name and last name must contain only letters, underscores or spaces')
        return name


class TalentInfoCreateDB(BaseModel):
    user_id: ObjectId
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


class FlexternTalentInfoDB(BaseModel):
    user_id: Optional[ObjectId] = None
    first_name: Optional[str] = ''
    last_name: Optional[str] = ''
    image_uri: Optional[str] = ''
    tagline: Optional[str] = ''
    professional_intro: Optional[str] = ''
    role: Optional[str] = ''
    current_residency: Optional[CurrentResidency] = CurrentResidency()
    expertise: Optional[Expertise] = Expertise()
    languages_speak: Optional[list[str]] = []
    languages_write: Optional[list[str]] = []
    languages_read: Optional[list[str]] = []
    educational_institute: Optional[FlexternEducationInstitute] = FlexternEducationInstitute()
    currency_preference: Optional[str] = ''
    hourly_rate: Optional[float] = 0.0
    work_experience: Optional[int] = 0
    social_links: Optional[list[SocialLinks]] = []
    rating: Optional[float] = 0.0
    projects_worked_on_count: Optional[int] = 0
    resume: Optional[Document] = {}
    org_slug_id: Optional[ObjectId] = ''
    other_educational_institutes: Optional[list[EducationInstitute]] = []


class TalentInfoUpdateDB(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    image_uri: Optional[str] = None
    tagline: Optional[str] = None
    role: Optional[str] = None
    professional_intro: Optional[str] = None
    current_residency: Optional[CurrentResidency] = None
    expertise: Optional[Expertise] = None
    languages_speak: Optional[list[str]] = None
    languages_write: Optional[list[str]] = None
    languages_read: Optional[list[str]] = None
    educational_institute: Optional[list[EducationInstitute]] = None
    currency_preference: Optional[str] = None
    hourly_rate: Optional[float] = None
    work_experience: Optional[int] = None
    social_links: Optional[list[SocialLinks]] = None
    # rating: Optional[float]
    # projects_worked_on_count: Optional[int]
    resume: Optional[Document] = None
    org_slug_id: Optional[ObjectId] = None
