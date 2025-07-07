from typing import Literal, Optional

from pydantic import Field, field_validator

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.models.org_admin.invitations import EmailRoleBase
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class AssignedEntity(BaseModel):
    entity_type: enums.Entity = Field(..., description='The type of the entity', examples=['CLIENT'])
    entity_id: ObjectId = Field(..., description='The ID of the entity', examples=['6710beb143ecdeaeffde0'])


class DepartmentCreateDB(BaseModel):
    department_name: str = Field(..., description='Name of the department', examples=['Java'])
    department_identifier: Optional[str] = Field(..., description='Identifier of the deparmtent', examples=['BFSI'])
    status: enums.OrganizationUnitStatus = Field(
        enums.OrganizationUnitStatus.ACTIVE, description='Status of the department', examples=[enums.OrganizationUnitStatus.ACTIVE, enums.OrganizationUnitStatus.INACTIVE]
    )
    org_slug_id: ObjectId = Field(..., description='Organisation Slug', examples=['6a8888888888888888888888'])
    created_by: AssignedEntity = Field(..., description='Creation Entity', examples=[AssignedEntity(entity_id='6a8888888888888888888888', entity_type=enums.Entity.CLIENT)])


class DepartmentCreateRequestDB(BaseModel):
    department_name: str = Field(..., description='Name of the department', examples=['Java'])
    department_identifier: str = Field(..., description='Identifier of the deparmtent', examples=['BFSI'])


class EmailRoleDepartment(EmailRoleBase):
    email: EmailStr = Field(..., description='Email', examples=['user@gmail.com'])
    app_role: Literal[enums.Role.DEPARTMENT_ADMIN, enums.Role.PROJECT_ADVISOR, enums.Role.FLEXTERN_TALENT]


class DepartmentCreateAndInvitationRequest(BaseModel):
    department_list: list[DepartmentCreateRequestDB | ObjectId] = Field(
        ...,
        description='The list of create departments or department id to create and invite users to',
        examples=[
            [
                DepartmentCreateRequestDB(department_name='Human Resources', department_identifier='HR'),
                DepartmentCreateRequestDB(department_name='Sales', department_identifier='Sales'),
                '6a8888888888888888888888',
            ]
        ],  # Example of an existing department ObjectId
    )
    user_ids_to_assign: Optional[list[ObjectId]] = Field(
        None, description='The list of existing user ids to map to the department', examples=[['6a8888888888888888888888', '6a8888888888888888888889']]
    )
    list_of_email_role: Optional[list[EmailRoleDepartment]] = Field(
        None,
        description='List of email role to invite',
        examples=[
            [
                EmailRoleDepartment(email='user1@example.com', app_role=enums.Role.DEPARTMENT_ADMIN, bulk_upload_id='6a8888888888888888888888'),
                EmailRoleDepartment(email='user2@example.com', app_role=enums.Role.FLEXTERN_TALENT, bulk_upload_id='6a8888888888888888888899'),
                EmailRoleDepartment(email='user3@example.com', app_role=enums.Role.PROJECT_ADVISOR, bulk_upload_id='6a8888888888888888888888'),
                EmailRoleDepartment(email='user4@example.com', app_role=enums.Role.PROJECT_ADVISOR),
            ]
        ],
    )

    @field_validator('department_list')
    def validate_unique_department_names(cls, v):
        # Filter out ObjectIds and only get DepartmentCreateRequestDB objects
        departments = [item for item in v if isinstance(item, DepartmentCreateRequestDB)]

        # Get all department names
        department_names = [dept.department_name for dept in departments]

        # Check for duplicates
        if len(department_names) != len(set(department_names)):
            duplicate_names = [name for name in department_names if department_names.count(name) > 1]
            raise ValueError(f"Duplicate department names found: {', '.join(set(duplicate_names))}")

        return v


class DepartmentUpdateRequest(BaseModel):
    department_name: Optional[str] = Field(None, description='The name of the department', example='Java')
    department_identifier: Optional[str] = Field(None, description='The identifier of the department', example='BFSI')


class DepartmentIdentifierRequest(BaseModel):
    department_name: str = Field(..., description='The name of the department', example='Banking and Finance and Science and Innovation')
