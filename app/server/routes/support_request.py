from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.support_request import SupportRequestCreateRequest
from app.server.services import support_request
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/support-request', summary='Creates a support request')
async def create_support_request(support_request_data: SupportRequestCreateRequest, team_id: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:

    data = await support_request.create_support_request(support_request_data, _token, team_id)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/support-request/count', summary='Returns count of support requests')
async def get_support_request_count(team_id: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:

    data = await support_request.get_support_request_count(_token, team_id)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/support-issue-types', summary='Returns issue types for support requests')
async def get_support_issue_types() -> dict[str, Any]:

    data = await support_request.get_support_issue_types()
    return {'status': 'SUCCESS', 'data': data}
