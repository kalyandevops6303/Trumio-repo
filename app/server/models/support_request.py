from typing import Annotated, Any, Optional

from pydantic import StringConstraints, model_validator

from app.server.models.custom_types import EmailStr
from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.static.constants import ISSUE_TYPE_TO_APPROVAL_CONFIG
from app.server.static.enums import ReportedEntityTypes, SupportIssueTypesChoices


class CreatedBy(BaseModel):
    entity_type: enums.Entity
    entity_id: str
    team_member_id: Optional[str] = ''


class SupportMetadata(BaseModel):
    reported_entity_type: ReportedEntityTypes
    reported_entity_id: str


class SupportRequestCreateRequest(BaseModel):
    to_email: EmailStr
    cc_email: list[EmailStr]
    description: Annotated[str, StringConstraints(min_length=3, max_length=500, strip_whitespace=True)]
    issue_type: str
    missing_name: str = ''
    support_metadata: SupportMetadata = None

    @model_validator(mode='before')
    @classmethod
    def check_issue_type(cls, values):
        issue_type, missing_name = values.get('issue_type'), values.get('missing_name')
        support_metadata = values.get('support_metadata')
        if missing_name and issue_type not in ISSUE_TYPE_TO_APPROVAL_CONFIG:
            raise ValueError(f'Invalid issue type. For missing name the issue types can be {list(ISSUE_TYPE_TO_APPROVAL_CONFIG.keys())}')
        if issue_type == SupportIssueTypesChoices.REPORT.value and not support_metadata:
            raise ValueError('You need to add support metadata for issue of type report')
        return values


class SupportRequestCreateDB(BaseModel):
    type: enums.SupportRequestType
    issue_type: str
    description: str
    created_by: CreatedBy
    metadata: Optional[dict[str, Any]] = None
    approval_id: str = ''
    missing_name: str = ''


class SupportRequestResponse(BaseModel):
    id: str
    missing_name: str
    approval_status: Optional[str] = None


class SupportIssueTypes(BaseModel):
    issue_types: list[str]
