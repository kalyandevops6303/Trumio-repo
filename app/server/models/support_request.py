from typing import Annotated, Any, Optional

from pydantic import Field, StringConstraints, model_validator

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.static.constants import ISSUE_TYPE_TO_APPROVAL_CONFIG
from app.server.static.enums import ReportedEntityTypes
from app.server.utils.schema_util import ObjectId


class CreatedBy(BaseModel):
    entity_type: enums.Entity
    entity_id: ObjectId
    team_member_id: Optional[ObjectId] = ''


class SupportMetadata(BaseModel):
    reported_entity_type: ReportedEntityTypes
    reported_entity_id: ObjectId


class SupportRequestCreateRequest(BaseModel):
    to_email: EmailStr = Field(..., description='Email of the recipient', examples=['example@example.com'])
    cc_email: list[EmailStr] = Field(..., description='List of email addresses to be cc', examples=[['example@example.com']])
    description: Annotated[str, StringConstraints(min_length=3, max_length=500, strip_whitespace=True)] = Field(
        ..., description='Description of the support request', examples=['This is a support request']
    )
    issue_type: Optional[str] = Field(default=None, description='Type of the support request', examples=['report'])
    missing_name: Optional[str] = Field(default='', description='Name of the missing entity', examples=['example'])
    # support_metadata: SupportMetadata = Field(default=None, description='Metadata of the support request')

    @model_validator(mode='after')
    def check_issue_type(self) -> 'SupportRequestCreateRequest':
        if self.issue_type and self.issue_type in ISSUE_TYPE_TO_APPROVAL_CONFIG and not self.missing_name:
            raise ValueError(f'Invalid issue type. For missing name the issue types can be {list(ISSUE_TYPE_TO_APPROVAL_CONFIG.keys())}')
        # if self.issue_type == SupportIssueTypesChoices.REPORT.value and not self.support_metadata:
        #    raise ValueError('You need to add support metadata for issue of type report')
        return self

    @model_validator(mode='after')
    def validate_cc_email_count(self) -> 'SupportRequestCreateRequest':
        if len(self.cc_email) > 1:
            raise ValueError('Only one email is required in cc_email')
        return self


class SupportRequestCreateDB(BaseModel):
    type: enums.SupportRequestType
    issue_type: Optional[str] = None
    description: str
    created_by: CreatedBy
    metadata: Optional[dict[str, Any]] = None
    approval_id: ObjectId = ''
    missing_name: str = ''


class SupportRequestResponse(BaseModel):
    id: str
    missing_name: str
    approval_status: Optional[str] = None


class SupportIssueTypes(BaseModel):
    issue_types: list[str]
