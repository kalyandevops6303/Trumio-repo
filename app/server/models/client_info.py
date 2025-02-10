from typing import Optional

from bson import ObjectId
from pydantic import constr, validator
from pydantic.fields import Field

from app.server.models import model_validators
from app.server.models.generic import BaseModel, PyObjectId
from app.server.models.talent_info import CurrentResidency, CurrentResidencyUpdateRequest, SocialLinks
from app.server.models.users_availability import UsersAvailabilityUpdate
from app.server.static.enums import CompanyStrength


class Interest(BaseModel):
    skills: list[str] = []
    tools: list[str] = []
    area: str = ''


class InterestUpdateRequest(BaseModel):
    skills: Optional[list[constr(min_length=0, max_length=24)]]
    tools: Optional[list[constr(min_length=0, max_length=24)]]
    area: Optional[constr(min_length=0, max_length=24)]

    _validate_skills = validator('skills', allow_reuse=True)(model_validators.list_validator(min_len=0, max_len=5))
    _validate_tools = validator('tools', allow_reuse=True)(model_validators.list_validator(min_len=0, max_len=5))


class EducationInstituteRequest(BaseModel):
    institution: constr(min_length=24, max_length=24)
    # education: constr(min_length=24, max_length=24)


class EducationInstitute(BaseModel):
    institution: str
    # education: str


class ClientInfoCreateRequest(BaseModel):
    first_name: constr(min_length=1, max_length=25)
    last_name: constr(min_length=1, max_length=25)
    image_uri: Optional[str]
    timezone: str
    title: str
    department: str
    linkedin_url: Optional[str]
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class ClientInfoUpdateRequest(BaseModel):
    first_name: Optional[constr(min_length=1, max_length=25)]
    last_name: Optional[constr(min_length=1, max_length=25)]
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
    rating: float = 0
    projects_listed_count: int = 0
    projects_worked_on_count: int = 0
    is_org_admin: bool = True
    org_slug_id: str = Field(default_factory=PyObjectId)

    @validator('org_slug_id', pre=True, always=True)
    def validate_org_slug_id(cls, value: ObjectId) -> str:
        return str(value) if isinstance(value, ObjectId) else value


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
    org_slug_id: Optional[str]


class OfficeAddress(BaseModel):
    country: constr(min_length=24, max_length=24)
    state: constr(min_length=24, max_length=24)
    city: constr(min_length=24, max_length=24)
    street_address: str = ''
    zip_code: str = ''
    building_number: str = ''


class OfficeAddressUpdateRequest(BaseModel):
    country: constr(min_length=24, max_length=24)
    state: constr(min_length=24, max_length=24)
    city: constr(min_length=24, max_length=24)
    street_address: Optional[str]
    building_number: Optional[str]
    zip_code: Optional[str]


class OrganisationCreateDB(BaseModel):
    company_logo: str = ''
    company_name: str = ''
    company_tagline: str = ''
    company_industry: str = ''
    company_strength: CompanyStrength = CompanyStrength.NONE
    office_address: list[OfficeAddress]
    social_links: list[SocialLinks] = []
    sub_domain: str
    org_slug_id: str


class OrganisationUpdateDB(BaseModel):
    company_logo: Optional[str] = ''
    company_name: Optional[str] = ''
    company_tagline: Optional[str] = ''
    company_industry: Optional[str] = ''
    company_strength: Optional[CompanyStrength] = CompanyStrength.NONE
    office_address: Optional[list[OfficeAddress]]
    social_links: Optional[list[SocialLinks]] = []
    sub_domain: Optional[str]
    org_slug_id: Optional[str]


class ClientInfoUpdateRequestV2(BaseModel):
    first_name: Optional[constr(min_length=1, max_length=25)]
    last_name: Optional[constr(min_length=1, max_length=25)]
    department: Optional[str]
    image_uri: Optional[str]
    company_name: Optional[str]
    company_logo: Optional[str]
    title: Optional[str]
    company_tagline: Optional[str]
    company_industry: Optional[constr(min_length=24, max_length=24)]
    company_strength: Optional[CompanyStrength]
    office_address: Optional[OfficeAddressUpdateRequest]
    social_links: Optional[list[SocialLinks]]


class ClientInfoCreateDBV2(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    image_uri: str = ''
    title: str = ''
    department: str = ''
    projects_listed_count: int = 0
    projects_worked_on_count: int = 0
    is_org_admin: bool = True
    org_slug_id: str
    is_flextern: bool = True
    social_links: Optional[list[SocialLinks]] = []


class ClientInfoUpdateDBV2(BaseModel):
    first_name: Optional[str]
    last_name: Optional[str]
    image_uri: Optional[str]
    title: Optional[str]
    department: Optional[str]
    org_slug_id: Optional[str]
    social_links: Optional[list[SocialLinks]] = []
