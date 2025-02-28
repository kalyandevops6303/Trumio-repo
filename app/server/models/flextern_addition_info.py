from typing import Annotated, Optional

from pydantic import StringConstraints

from app.server.models.file_upload import Document
from app.server.models.generic import BaseModel
from app.server.static.enums import Gender
from app.server.utils.schema_util import ObjectId


class EducationalInstitueDB(BaseModel):

    institute_email: Optional[str] = None
    institute_email_verify: bool = False
    institution: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    degree: Annotated[str, StringConstraints(min_length=24, max_length=24)]
    start_year: int
    grad_year: int


class UpdateEducationalInstitueDB(BaseModel):
    institute_email: Optional[str] = None
    institute_email_verify: Optional[bool] = None
    institution: Optional[Annotated[str, StringConstraints(min_length=24, max_length=24)]] = None
    degree: Optional[Annotated[str, StringConstraints(min_length=24, max_length=24)]] = None
    start_year: Optional[int] = None
    grad_year: Optional[int] = None


class TalentsAdditionInfoCreateDB(BaseModel):
    user_id: ObjectId
    gender: Gender
    country: Annotated[ObjectId, StringConstraints(min_length=24, max_length=24)]
    identity_verification: Optional[Document] = {}
    org_slug_id: Optional[ObjectId] = ''


class TalentsUpdateAdditionInfoDB(BaseModel):
    user_id: Optional[ObjectId] = None
    gender: Optional[Gender] = None
    country: Optional[Annotated[ObjectId, StringConstraints(min_length=24, max_length=24)]] = None
    identity_verification: Optional[Document] = None
    org_slug_id: Optional[ObjectId] = None
