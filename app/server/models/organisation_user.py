from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static import enums


class OrganisationUserFilter(BaseModel):
    role_type: enums.OrganisationUserRole = Field(..., description='Role type', examples=[enums.OrganisationUserRole.CORPORATE_ADMIN.value, enums.OrganisationUserRole.CORPORATE_USER.value])
