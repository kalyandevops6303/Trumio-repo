from typing import Optional

from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class OrganisationUserFilter(BaseModel):
    role_type: enums.OrganisationUserRole = Field(
        ...,
        description='Role type',
        examples=[
            enums.OrganisationUserRole.CORPORATE_ADMIN.value,
            enums.OrganisationUserRole.CORPORATE_USER.value,
            enums.OrganisationUserRole.DEPARTMENT_ADMIN,
            enums.OrganisationUserRole.PROJECT_ADVISOR,
            enums.OrganisationUserRole.FLEXTERN_TALENT,
        ],
    )


class OrganisationUserUpdateRequest(BaseModel):
    first_name: Optional[str] = Field(None, description='First name', examples=['John'])
    last_name: Optional[str] = Field(None, description='Last name', examples=['Doe'])
    department_id: Optional[ObjectId] = Field(None, description='Department id', examples=['67dbc45dc5bace9f1a3457c3'])


class OrganisationUserToggleStatusRequest(BaseModel):
    org_unit_type: enums.OrganizationUnitType = Field(
        ..., description='Organisation unit type', examples=[enums.OrganizationUnitType.DEPARTMENT.value, enums.OrganizationUnitType.COHORT.value, enums.OrganizationUnitType.ORGANISATION.value]
    )
    org_unit_id: Optional[ObjectId] = Field(None, description='Organisation unit id', examples=['67dbc45dc5bace9f1a3457c3'])
