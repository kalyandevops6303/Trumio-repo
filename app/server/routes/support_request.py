from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.support_request import SupportIssueTypes, SupportRequestCreateRequest
from app.server.services import support_request
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/support-request', summary='Creates a support request')
async def create_support_request(support_request_data: SupportRequestCreateRequest, team_id: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:

    data = await support_request.create_support_request(support_request_data, _token, team_id)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/support-request/count', summary='Returns count of support requests', deprecated=True)
async def get_support_request_count(team_id: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:

    data = await support_request.get_support_request_count(_token, team_id)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/support-issue-types', summary='Returns issue types for support requests')
async def get_support_issue_types() -> dict[str, Any]:

    data = await support_request.get_support_issue_types()
    return {'status': 'SUCCESS', 'data': data}


@router.post('/support-requests/paginated', summary='Gets a list of support requests for issue_types')
async def get_support_requests_paginated(
    issue_types_list: SupportIssueTypes, team_id: Optional[str] = None, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))
):

    data = await support_request.get_support_requests_paginated(team_id if team_id else _token['user_id'], issue_types_list.issue_types, page, page_size)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/support-request/{support_request_id}', summary='Deletes a support request')
async def delete_support_request(support_request_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))):

    await support_request.delete_support_request(support_request_id)

    return {'status': 'SUCCESS', 'message': 'Support request deleted successfully'}


# @router.get('/check-report-submission', summary='Checks if a report has been done by a user for the reported_entity_type and reported_entity_id')
# async def check_report_submission(reported_entity_type: str, reported_entity_id: str, team_id: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))):

#     data = await support_request.check_report_submission(reported_entity_id, reported_entity_type, team_id if team_id else _token['user_id'])
#     return {'status': 'SUCCESS', 'data': data}
