from typing import Any, Optional

from pydantic import constr

from app.server.models.generic import BaseModel


class AssessmentCreateDB(BaseModel):
    candidate_name: str
    candidate_email: str
    user_id: str
    assessments: list[dict[str, Any]] = []
    not_assessments: list[dict[str, Any]] = []
    exam_counter: int
    recommendation_id: list[str] = []


class AssessmentUpdateRequest(BaseModel):
    candidate_name: Optional[str]
    candidate_email: Optional[str]
    user_id: Optional[str]
    assessments: Optional[list[dict[str, Any]]]
    not_assessments: Optional[list[dict[str, Any]]]
    exam_counter: Optional[int]
    recommendation_id: Optional[list[str]]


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
    email: Optional[str]
    report_id: Optional[int]
    candidate_id: Optional[int]
    assessment_id: Optional[int]
    expertise_id: Optional[str]
    expertise_type: Optional[str]
    invite_link: Optional[str]
    name: Optional[str]
    status: Optional[str]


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
    assessment_grade: Optional[str]
    hidden: Optional[bool]
    retake_date: Optional[int]
    assessment_id: Optional[int]
    candidate_id: Optional[int]
    completed_date: Optional[str]
    cut_off: Optional[int]
    invite_status: Optional[str]
    offtab_count: Optional[int]
    overall_percentage: Optional[float]
    registration_fields: Optional[list[constr(min_length=24, max_length=24)]]
    report_id: Optional[int]
    report_link: Optional[str]
    sections: Optional[list[constr(min_length=24, max_length=24)]]
