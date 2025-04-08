from typing import Any

from fastapi import APIRouter, Depends

from app.response_schemas import support_request_v2
from app.server.models.support_request import SupportRequestCreateRequest
from app.server.services import support_request
from app.server.static.enums import Role, SupportRequestType
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/support-request', summary='Creates a support request', responses=support_request_v2.json_response_schemas['support_request_response_schema.json'])
async def create_support_request(support_request_data: SupportRequestCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:

    data = await support_request.create_support_request(support_request_data, _token, support_request_type=SupportRequestType.FRESHDESK)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/support-issue-types', summary='Returns issue types for support requests', responses=support_request_v2.json_response_schemas['support-issue-types_response_schema.json'])
async def get_support_issue_types() -> dict[str, Any]:

    data = await support_request.get_support_issue_types(support_request_type=SupportRequestType.FRESHDESK)
    return {'status': 'SUCCESS', 'data': data}
