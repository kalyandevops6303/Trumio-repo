from typing import Optional

from pydantic import constr
from pydantic.fields import Field

from app.server.models.file_upload import Document
from app.server.models.generic import BaseModel, PyObjectId
from app.server.static.enums import Gender


class EducationalInstitueDB(BaseModel):

    institute_email: Optional[str]
    institute_email_verify: bool = False
    institution: constr(min_length=24, max_length=24)
    degree: constr(min_length=24, max_length=24)
    start_year: int
    grad_year: int


class UpdateEducationalInstitueDB(BaseModel):
    institute_email: Optional[str]
    institute_email_verify: Optional[bool]
    institution: Optional[constr(min_length=24, max_length=24)]
    degree: Optional[constr(min_length=24, max_length=24)]
    start_year: Optional[int]
    grad_year: Optional[int]


class TalentsAdditionInfoCreateDB(BaseModel):
    user_id: str
    gender: Gender
    country: constr(min_length=24, max_length=24)
    educational_institute: EducationalInstitueDB = {}
    identity_verification: Optional[Document] = {}
    org_slug_id: Optional[str] = Field(default_factory=PyObjectId)


class TalentsUpdateAdditionInfoDB(BaseModel):
    user_id: Optional[str]
    gender: Optional[Gender]
    country: Optional[constr(min_length=24, max_length=24)]
    educational_institute: Optional[EducationalInstitueDB]
    identity_verification: Optional[Document]
    org_slug_id: Optional[str]
