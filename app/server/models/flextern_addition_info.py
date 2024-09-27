from app.server.models.generic import BaseModel


class EducationalInstitueDB(BaseModel):

    institute_email: str
    institute_email_verify: bool
    institution: constr(min_length=24, max_length=24)
    degree: constr(min_length=24, max_length=24)
    start_year: int
    grad_year: int


class TalentsAdditionInfoCreateDB(BaseModel):
    user_id: str
    gender: constr(min_length=24, max_length=24)
    country: constr(min_length=24, max_length=24)
    educational_institute: EducationalInstitueDB
