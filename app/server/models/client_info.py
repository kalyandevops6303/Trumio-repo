from typing import Annotated, Optional

from annotated_types import Len
from pydantic import Field, StringConstraints

from app.server.models.generic import BaseModel
from app.server.models.talent_info import CurrentResidency, CurrentResidencyUpdateRequest, SocialLinks
from app.server.models.users_availability import UsersAvailabilityUpdate
from app.server.static.enums import CompanyStrength
from app.server.utils.schema_util import ObjectId


class Interest(BaseModel):
    skills: list[str] = []
    tools: list[str] = []
    area: str = ''


class InterestUpdateRequest(BaseModel):
    skills: Optional[Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=0, max_length=5)]] = None
    tools: Optional[Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=0, max_length=5)]] = None
    area: Optional[Annotated[str, StringConstraints(min_length=0, max_length=24)]] = None

    _validate_skills: Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=0, max_length=5)] = None
    _validate_tools: Annotated[list[Annotated[str, StringConstraints(min_length=0, max_length=24)]], Len(min_length=0, max_length=5)] = None


class EducationInstituteRequest(BaseModel):
    institution: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    # education: constr(min_length=24, max_length=24)


class EducationInstitute(BaseModel):
    institution: str
    # education: str


class ClientInfoCreateRequest(BaseModel):
    first_name: Annotated[str, StringConstraints(min_length=1, max_length=25)] = Field(..., description='First name of the user', examples=['John'])
    last_name: Annotated[str, StringConstraints(min_length=1, max_length=25)] = Field(..., description='Last name of the user', examples=['Doe'])
    image_uri: Optional[str] = Field(default=None, description='Image URI of the user', examples=['https://example.com/image.jpg'])
    timezone: str = Field(..., description='Timezone of the user', examples=['Asia/Kolkata'])
    title: str = Field(..., description='Title of the user', examples=['Software Engineer'])
    department: str = Field(..., description='Department of the user', examples=['Engineering'])
    linkedin_url: Optional[str] = Field(default=None, description='LinkedIn URL of the user', examples=['https://www.linkedin.com/in/john-doe'])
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
    user_id: ObjectId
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
    org_slug_id: ObjectId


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
    org_slug_id: Optional[ObjectId] = None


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
    org_slug_id: ObjectId


class OrganisationUpdateDB(BaseModel):
    company_logo: Optional[str] = ''
    company_name: Optional[str] = ''
    company_tagline: Optional[str] = ''
    company_industry: Optional[str] = ''
    company_strength: Optional[CompanyStrength] = CompanyStrength.NONE
    office_address: Optional[list[OfficeAddress]] = None
    social_links: Optional[list[SocialLinks]] = []
    sub_domain: Optional[str] = None
    org_slug_id: Optional[ObjectId] = None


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
    user_id: ObjectId
    first_name: str
    last_name: str
    image_uri: str = ''
    title: str = ''
    department: str = ''
    projects_listed_count: int = 0
    projects_worked_on_count: int = 0
    is_org_admin: bool = True
    org_slug_id: ObjectId
    is_flextern: bool = True
    social_links: Optional[list[SocialLinks]] = []


class ClientInfoUpdateDBV2(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    image_uri: Optional[str] = None
    title: Optional[str] = None
    department: Optional[str] = None
    org_slug_id: Optional[ObjectId] = None
    social_links: Optional[list[SocialLinks]] = []
