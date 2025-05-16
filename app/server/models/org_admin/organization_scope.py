from typing import Annotated, Optional

from annotated_types import Len
from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class OrganizationUnit(BaseModel):
    unit_type: enums.OrganizationUnitType = Field(..., description='Collection name of the organization unit', example=['DEPARTMENT'])
    unit_id: ObjectId = Field(..., description='The ID of the organization unit', example=['6800d9faacbe3df9b1e0583g'])


class AssignedEntity(BaseModel):
    entity_type: enums.Entities = Field(..., description='The type of entity', example=['CLIENT'])
    entity_id: Optional[ObjectId] = Field(..., description='The ID of the user', example=['6800d9faacbe3df9b1e0583g'])


class CreateUserOrganizationScopeDB(BaseModel):
    assigned_to: AssignedEntity = Field(..., description='The ID of the user to whom the organization unit is assigned', example=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    org_unit: OrganizationUnit = Field(
        ..., description='The organization unit to which the user belongs', example=[{'unit_type': 'DEPARTMENT', 'unit_id': '6800d9faacbe3df9b1e0583g', 'unit_slug_id': 'department_id'}]
    )
    assigned_by: AssignedEntity = Field(..., description='The entity that assigned the organization unit to the user', example=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    status: enums.OrganizationUnitStatus = Field(default=enums.OrganizationUnitStatus.ACTIVE, description='The status of the organization unit assignment', example=['ACTIVE'])
    org_slug_id: ObjectId = Field(..., description='The slug ID of the organization unit', example=['6a00d9faacbe3df9b1e0583g'])


class CreateUserOrganizationScopeHistoryDB(BaseModel):
    assigned_to: AssignedEntity = Field(..., description='The ID of the user to whom the organization unit is assigned', example=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    org_unit: OrganizationUnit = Field(
        ..., description='The organization unit to which the user belongs', example=[{'unit_type': 'DEPARTMENT', 'unit_id': '6800d9faacbe3df9b1e0583g', 'unit_slug_id': 'department_id'}]
    )
    assigned_by: AssignedEntity = Field(..., description='The entity that assigned the organization unit to the user', example=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    status: enums.OrganizationUnitHistoryStatus = Field(
        default=enums.OrganizationUnitHistoryStatus.ASSIGNED, description='The status of the organization unit assignment', example=['ASSIGNED', 'UNASSIGNED']
    )
    org_slug_id: ObjectId = Field(..., description='The slug ID of the organization unit', example=['6a00d9faacbe3df9b1e0583g'])


class DepartmentCreateDB(BaseModel):
    name: Annotated[str, Len(1, 100)] = Field(..., description='The name of the department', example='Java')
    created_by: AssignedEntity = Field(..., description='The entity that created the department', example=[{'entity_type': 'CLIENT', 'entity_id': '6800d9faacbe3df9b1e0583g'}])
    status: enums.OrganizationUnitStatus = Field(default=enums.OrganizationUnitStatus.ACTIVE, description='The status of the department', example=['ACTIVE'])
    org_slug_id: ObjectId = Field(..., description='The slug ID of the organization unit', example=['6a00d9faacbe3df9b1e0583g'])
