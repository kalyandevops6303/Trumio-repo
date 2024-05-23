from typing import Any

from app.server.models.generic import BaseModel
from app.server.static.enums import ApprovalType


class ApprovalCreateDB(BaseModel):
    method: str
    user_email: str
    query_params: list[str] = []
    management: str
    status: ApprovalType = ApprovalType.IN_PROCESS
    path: str
    request_body: dict[str, Any] = {}
