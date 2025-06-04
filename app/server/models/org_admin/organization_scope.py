from typing import Annotated, Optional

from annotated_types import Len
from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class OrganizationUnit(BaseModel):
    unit_type: enums.OrganizationUnitType = Field(..., description='Collection name of the organization unit', examples=['DEPARTMENT'])
    unit_id: ObjectId = Field(..., description='The ID of the organization unit', examples=['6800d9faacbe3df9b1e0583g'])


class AssignedEntity(BaseModel):
    entity_type: enums.Entities = Field(..., description='The type of entity', examples=['CLIENT'])
    entity_id: Optional[ObjectId] = Field(default=None, description='The ID of the user', examples=['6800d9faacbe3df9b1e0583g'])


class CreateUserOrganizationScopeDB(BaseModel):
    assigned_to: AssignedEntity = Field(..., description='The ID of the user to whom the organization unit is assigned', examples=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    org_unit: OrganizationUnit = Field(
        ..., description='The organization unit to which the user belongs', examples=[{'unit_type': 'DEPARTMENT', 'unit_id': '6800d9faacbe3df9b1e0583g', 'unit_slug_id': 'department_id'}]
    )
    assigned_by: AssignedEntity = Field(..., description='The entity that assigned the organization unit to the user', examples=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    status: enums.OrganizationUnitStatus = Field(default=enums.OrganizationUnitStatus.ACTIVE, description='The status of the organization unit assignment', examples=['ACTIVE'])
    org_slug_id: ObjectId = Field(..., description='The slug ID of the organization unit', examples=['6a00d9faacbe3df9b1e0583g'])


class CreateUserOrganizationScopeHistoryDB(BaseModel):
    assigned_to: AssignedEntity = Field(..., description='The ID of the user to whom the organization unit is assigned', examples=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    org_unit: OrganizationUnit = Field(
        ..., description='The organization unit to which the user belongs', examples=[{'unit_type': 'DEPARTMENT', 'unit_id': '6800d9faacbe3df9b1e0583g', 'unit_slug_id': 'department_id'}]
    )
    assigned_by: AssignedEntity = Field(..., description='The entity that assigned the organization unit to the user', examples=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    status: enums.OrganizationUnitHistoryStatus = Field(
        default=enums.OrganizationUnitHistoryStatus.ASSIGNED, description='The status of the organization unit assignment', examples=['ASSIGNED', 'UNASSIGNED']
    )
    org_slug_id: ObjectId = Field(..., description='The slug ID of the organization unit', examples=['6a00d9faacbe3df9b1e0583g'])


class DepartmentCreateDB(BaseModel):
    name: Annotated[str, Len(1, 100)] = Field(..., description='The name of the department', examples=['Java'])
    created_by: AssignedEntity = Field(..., description='The entity that created the department', examples=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    status: enums.OrganizationUnitStatus = Field(default=enums.OrganizationUnitStatus.ACTIVE, description='The status of the department', examples=['ACTIVE'])
    org_slug_id: ObjectId = Field(..., description='The slug ID of the organization unit', examples=['6a00d9faacbe3df9b1e0583g'])
