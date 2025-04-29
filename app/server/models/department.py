from typing import Annotated, Optional

from annotated_types import Len
from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.utils.schema_util import ObjectId


class AssignedEntity(BaseModel):
    entity_type: enums.Entity = Field(..., description='The type of the entity', example=['CLIENT'])
    entity_id: ObjectId = Field(..., description='The ID of the entity', example=['6710beb143ecdeaeffde0'])


class DepartmentCreateDB(BaseModel):
    department_name: str
    department_identifier: Optional[str] = ''
    created_by: AssignedEntity
    status: enums.DepartmentStatus
    org_slug_id: ObjectId


class DepartmentCreateRequest(BaseModel):
    department_name: Annotated[str, Len(1, 100)] = Field(..., description='The name of the department', example='Java')
    department_identifier: Optional[Annotated[str, Len(1, 100)]] = Field(..., description='The identifier of the department', example='BFSI')
    status: enums.DepartmentStatus = Field(default=enums.DepartmentStatus.ACTIVE, description='The status of the department', example='ACTIVE')
    org_slug_id: ObjectId = Field(..., description='The slug ID of the organization unit', example='6a00d9faacbe3df9b1e0583g')
