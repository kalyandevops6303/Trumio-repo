from typing import Annotated

from annotated_types import Ge, Len
from pydantic import Field, field_validator, model_validator

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.utils.date_utils import get_current_timestamp
from app.server.utils.schema_util import ObjectId


class CohortCreateDB(BaseModel):
    name: Annotated[str, Len(1, 100)] = Field(..., description='The name of the cohort')
    start_date: Annotated[int, Ge(0)] = Field(..., description='The start date of the cohort')
    end_date: Annotated[int, Ge(0)] = Field(..., description='The end date of the cohort')
    status: enums.OrganizationUnitStatus = Field(default=enums.OrganizationUnitStatus.ACTIVE, description='The status of the cohort')
    skills: Annotated[list[ObjectId], Len(1, 100)] = Field(..., description='The skills required for the cohort')
    pre_assessment: ObjectId = Field(..., description='The pre-assessment for the cohort')
    post_assessment: ObjectId = Field(..., description='The post-assessment for the cohort')

    @model_validator(mode='after')
    def validate_cohort_dates(self):
        if self.start_date > self.end_date:
            raise ValueError('Start date must be before end date')
        return self

    @field_validator('start_date', 'end_date')
    def validate_past_date(cls, value: int):
        if value < get_current_timestamp():
            raise ValueError('Date cannot be in the past')
        return value
