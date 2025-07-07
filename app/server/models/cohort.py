from datetime import timedelta
from typing import Annotated, Literal, Optional

from annotated_types import Ge, Len
from pydantic import Field, field_validator, model_validator

from app.server.models.generic import BaseModel
from app.server.models.org_admin.department import AssignedEntity
from app.server.models.org_admin.invitations import EmailRoleBase
from app.server.static import enums
from app.server.utils.date_utils import get_today_midnight_time
from app.server.utils.schema_util import ObjectId


class CohortCreateRequest(BaseModel):
    name: Annotated[str, Len(1, 100)] = Field(..., description='The name of the cohort', examples=['Cohort 1'])
    start_date: Annotated[int, Ge(0)] = Field(..., description='The start date of the cohort', examples=[1747128955000])
    end_date: Optional[int] = Field(None, description='The end date of the cohort', examples=[1747128955000])
    status: enums.OrganizationUnitStatus = Field(default=enums.OrganizationUnitStatus.ACTIVE, description='The status of the cohort', examples=[enums.OrganizationUnitStatus.ACTIVE.value])
    skills: Annotated[list[ObjectId], Len(1, 100)] = Field(..., description='The skills required for the cohort', examples=[['6a8888888888888888888888']])
    pre_assessment: ObjectId = Field(..., description='The pre-assessment for the cohort', examples=['6a8888888888888888888888'])
    post_assessment: ObjectId = Field(..., description='The post-assessment for the cohort', examples=['6a8888888888888888888888'])
    department_id: ObjectId = Field(..., description='The department id for the cohort', examples=['6a8888888888888888888888'])

    @field_validator('start_date')
    def validate_past_date(cls, value: int):
        if value < get_today_midnight_time():
            raise ValueError('Date cannot be in the past')
        return value

    @model_validator(mode='after')
    def add_default_end_date(self):
        if self.end_date is None:
            self.end_date = self.start_date + int(timedelta(days=180).total_seconds() * 1000)
        if self.end_date < get_today_midnight_time():
            raise ValueError('End date cannot be in the past')
        if self.end_date < self.start_date:
            raise ValueError('End date cannot be before start date')
        return self

    @model_validator(mode='after')
    def validate_different_assessment_ids(self):
        if self.pre_assessment == self.post_assessment:
            raise ValueError('Pre-assessment and post-assessment cannot be the same')
        return self


class CohortCreateDB(BaseModel):
    name: Annotated[str, Len(1, 100)] = Field(..., description='The name of the cohort', examples=['Cohort 1'])
    start_date: Annotated[int, Ge(0)] = Field(..., description='The start date of the cohort', examples=[1747128955000])
    end_date: Annotated[int, Ge(0)] = Field(..., description='The end date of the cohort', examples=[1747128955000])
    status: enums.OrganizationUnitStatus = Field(default=enums.OrganizationUnitStatus.ACTIVE, description='The status of the cohort', examples=[enums.OrganizationUnitStatus.ACTIVE.value])
    skills: Annotated[list[ObjectId], Len(1, 100)] = Field(..., description='The skills required for the cohort', examples=[['6a8888888888888888888888']])
    pre_assessment: ObjectId = Field(..., description='The pre-assessment for the cohort', examples=['6a8888888888888888888888'])
    post_assessment: ObjectId = Field(..., description='The post-assessment for the cohort', examples=['6a8888888888888888888888'])
    created_by: AssignedEntity = Field(..., description='User who created the cohort', examples=[{'entity_id': '6a8888888888888888888888', 'entity_type': enums.Role.CLIENT}])
    department_id: ObjectId = Field(..., description='The department id for the cohort', examples=['6a8888888888888888888888'])
    org_slug_id: str = Field(..., description='The org slug id for the cohort', examples=['6a8888888888888888888888'])


class EmailRoleCohort(EmailRoleBase):
    app_role: Literal[enums.Role.PROJECT_ADVISOR, enums.Role.FLEXTERN_TALENT] = Field(..., description='The role of the user', examples=[enums.Role.PROJECT_ADVISOR, enums.Role.FLEXTERN_TALENT])


class CohortCreationAndInvitationRequest(BaseModel):
    cohort_list: list[CohortCreateRequest | ObjectId] = Field(
        ...,
        description='The list of cohort create Request or cohort id to create and invite users to',
        examples=[
            [
                {
                    'name': 'Cohort 1',
                    'start_date': 1747128955000,
                    'end_date': 1747128955000,
                    'status': enums.OrganizationUnitStatus.ACTIVE,
                    'skills': ['6a8888888888888888888888'],
                    'pre_assessment': '6a8888888888888888888888',
                    'post_assessment': '6a8888888888888888888888',
                    'department_id': '6a8888888888888888888888',
                },
                '6a8888888888888888888888',
            ]
        ],
    )
    user_ids_to_assign: Optional[list[ObjectId]] = Field(None, description='The list of existing user ids to map to the cohort', examples=[['6a8888888888888888888888', '6a8888888888888888888889']])
    list_of_email_role: Optional[list[EmailRoleCohort]] = Field(
        None,
        description='List of emails with roles to invite',
        examples=[
            [
                EmailRoleCohort(email='user1@gmail.com', app_role=enums.Role.PROJECT_ADVISOR, bulk_upload_id='6a8888888888888888888888'),
                EmailRoleCohort(email='user2@gmail.com', app_role=enums.Role.FLEXTERN_TALENT, bulk_upload_id='6a8888888888888888888889'),
            ]
        ],
    )


class CohortAndProjectAssignmentRequest(BaseModel):
    cohort_list: Optional[list[ObjectId]] = Field(None, description='The list of cohort ids to assign to the user', examples=[['6a8888888888888888888888']])
    project_list: Optional[list[ObjectId]] = Field(None, description='The list of project ids to assign to the user', examples=[['6a8888888888888888888888']])
    user_ids_to_assign: list[ObjectId] = Field(..., description='The list of existing user ids to map to the cohort/project', examples=[['6a8888888888888888888888', '6a8888888888888888888889']])

    @model_validator(mode='after')
    def validate_cohort_and_project_assignment(self):
        if self.cohort_list is None and self.project_list is None:
            raise ValueError('Either cohort_list or project_list must be provided for assignment')
        return self
