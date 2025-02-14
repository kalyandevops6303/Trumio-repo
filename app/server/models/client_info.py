from typing import Annotated, Optional

from bson import ObjectId
from pydantic import StringConstraints, field_validator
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
    skills: Optional[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]]] = None
    tools: Optional[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]]] = None
    area: Optional[Annotated[str, StringConstraints(min_length=0, max_length=24)]] = None

    _validate_skills = field_validator('skills', mode='before')(model_validators.list_validator(min_len=0, max_len=5))
    _validate_tools = field_validator('tools', mode='before')(model_validators.list_validator(min_len=0, max_len=5))


class EducationInstituteRequest(BaseModel):
    institution: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    # education: constr(min_length=24, max_length=24)


class EducationInstitute(BaseModel):
    institution: str
    # education: str


class ClientInfoCreateRequest(BaseModel):
    first_name: Annotated[str, StringConstraints(min_length=1, max_length=25)]
    last_name: Annotated[str, StringConstraints(min_length=1, max_length=25)]
    image_uri: Optional[str] = None
    timezone: str
    title: str
    department: str
    linkedin_url: Optional[str] = None
    # _validate_first_name = validator('first_name', allow_reuse=True)(model_validators.no_special_characters)
    # _validate_last_name = validator('last_name', allow_reuse=True)(model_validators.no_special_characters)


class ClientInfoUpdateRequest(BaseModel):
    first_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = None
    last_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = None
    image_uri: Optional[str] = None
    company_name: Optional[str] = None
    company_logo: Optional[str] = None
    educational_institute: Optional[list[EducationInstituteRequest]] = None
    title: Optional[str] = None
    company_tagline: Optional[str] = None
    company_industry: Optional[Annotated[str, StringConstraints(min_length=24, max_length=24)]] = None
    company_strength: Optional[CompanyStrength] = None
    office_address: Optional[CurrentResidencyUpdateRequest] = None
    social_links: Optional[list[SocialLinks]] = None
    project_area_of_interest: Optional[InterestUpdateRequest] = None
    currency_preference: Optional[str] = None
    availability: Optional[UsersAvailabilityUpdate] = None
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

    @field_validator('org_slug_id', mode='before')
    def validate_org_slug_id(cls, value: ObjectId) -> str:
        return str(value) if isinstance(value, ObjectId) else value


class ClientInfoUpdateDB(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    image_uri: Optional[str] = None
    company_name: Optional[str] = None
    company_logo: Optional[str] = None
    educational_institute: Optional[list[EducationInstitute]] = None
    title: Optional[str] = None
    company_tagline: Optional[str] = None
    company_industry: Optional[str] = None
    company_strength: Optional[CompanyStrength] = None
    office_address: Optional[CurrentResidency] = None
    social_links: Optional[list[SocialLinks]] = None
    project_area_of_interest: Optional[Interest] = None
    currency_preference: Optional[str] = None
    org_slug_id: Optional[str] = None


class OfficeAddress(BaseModel):
    country: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    state: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    city: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    street_address: str = ''
    zip_code: str = ''
    building_number: str = ''


class OfficeAddressUpdateRequest(BaseModel):
    country: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    state: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    city: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    street_address: Optional[str] = None
    building_number: Optional[str] = None
    zip_code: Optional[str] = None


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
    office_address: Optional[list[OfficeAddress]] = None
    social_links: Optional[list[SocialLinks]] = []
    sub_domain: Optional[str] = None
    org_slug_id: Optional[str] = None


class ClientInfoUpdateRequestV2(BaseModel):
    first_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = None
    last_name: Optional[Annotated[str, StringConstraints(min_length=1, max_length=25)]] = None
    department: Optional[str] = None
    image_uri: Optional[str] = None
    company_name: Optional[str] = None
    company_logo: Optional[str] = None
    title: Optional[str] = None
    company_tagline: Optional[str] = None
    company_industry: Optional[Annotated[str, StringConstraints(min_length=24, max_length=24)]] = None
    company_strength: Optional[CompanyStrength] = None
    office_address: Optional[OfficeAddressUpdateRequest] = None
    social_links: Optional[list[SocialLinks]] = None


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
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    image_uri: Optional[str] = None
    title: Optional[str] = None
    department: Optional[str] = None
    org_slug_id: Optional[str] = None
    social_links: Optional[list[SocialLinks]] = []
