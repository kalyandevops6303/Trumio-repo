from typing import Annotated, Any, Optional

from pydantic import StringConstraints

from app.server.models.generic import BaseModel
from app.server.utils.schema_util import ObjectId


class AssessmentCreateDB(BaseModel):
    candidate_name: str
    candidate_email: str
    user_id: ObjectId
    assessments: list[dict[str, Any]] = []
    not_assessments: list[dict[str, Any]] = []
    exam_counter: int
    recommendation_id: list[str] = []


class AssessmentUpdateRequest(BaseModel):
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    user_id: Optional[ObjectId] = None
    assessments: Optional[list[dict[str, Any]]] = None
    not_assessments: Optional[list[dict[str, Any]]] = None
    exam_counter: Optional[int] = None
    recommendation_id: Optional[list[str]] = None


class AssessmentAddRequest(BaseModel):
    email: str
    report_id: int
    candidate_id: int
    assessment_id: int
    expertise_id: str
    expertise_type: str
    invite_link: str
    name: str
    status: str


class AssessmentIndividualUpdateRequest(BaseModel):
    email: Optional[str] = None
    report_id: Optional[int] = None
    candidate_id: Optional[int] = None
    assessment_id: Optional[int] = None
    expertise_id: Optional[str] = None
    expertise_type: Optional[str] = None
    invite_link: Optional[str] = None
    name: Optional[str] = None
    status: Optional[str] = None


class ResultAddRequest(BaseModel):
    assessment_grade: str
    assessment_name: str
    hidden: bool
    retake_date: int
    assessment_id: int
    candidate_id: int
    completed_date: str
    cut_off: int
    invite_status: str
    offtab_count: int
    overall_percentage: float
    registration_fields: dict[str, Any] = {}
    report_id: int
    report_link: str
    sections: dict[str, Any] = {}


class ResultUpdateRequest(BaseModel):
    assessment_grade: Optional[str] = None
    hidden: Optional[bool] = None
    retake_date: Optional[int] = None
    assessment_id: Optional[int] = None
    candidate_id: Optional[int] = None
    completed_date: Optional[str] = None
    cut_off: Optional[int] = None
    invite_status: Optional[str] = None
    offtab_count: Optional[int] = None
    overall_percentage: Optional[float] = None
    registration_fields: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
    report_id: Optional[int] = None
    report_link: Optional[str] = None
    sections: Optional[list[Annotated[str, StringConstraints(min_length=24, max_length=24)]]] = None
