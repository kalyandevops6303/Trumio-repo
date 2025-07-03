from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.cohort import CohortAndProjectAssignmentRequest, CohortCreationAndInvitationRequest
from app.server.services.org_admin import cohort
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/cohort/create-and-invite', summary='Creates cohorts and invites users to them')
async def create_and_invite(request: CohortCreationAndInvitationRequest, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.cohort_creation_and_invitation(request, token['user_id'])
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/list', summary='Gets all cohorts according to cohort status')
async def get_cohorts_list(
    department_id: Optional[str] = None, cohort_status: enums.CohortStatus = enums.CohortStatus.ACTIVE, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))
) -> dict[str, Any]:
    data = await cohort.get_cohorts_list(token['user_id'], department_id, cohort_status, page, page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/status/toggle', summary='Toggles the status of a cohort')
async def toggle_cohort_status(cohort_id: str, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.toggle_cohort_status(cohort_id, token['user_id'])
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/assessments/dropdown', summary='Gets all assessments for dropdown')
async def get_cohort_assessments_dropdown_data(page: int = 1, page_size: int = 10, _=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.get_cohort_assessments_dropdown_data(page, page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/projects/list', summary='Gets all projects for a cohort')
async def get_cohort_projects_list(cohort_id: str, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.get_cohort_projects_list(cohort_id, token['user_id'], page, page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/cohort/project/assignment', summary='Assigns a cohort/project to project advisors')
async def cohort_project_assignment(request: CohortAndProjectAssignmentRequest, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.cohort_project_assignment(request, token['user_id'])
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/project/list', summary='Gets all cohorts and projects for a client')
async def cohort_project_list(cohort_page: int = 1, cohort_page_size: int = 10, project_page: int = 1, project_page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.cohort_project_list(token['user_id'], cohort_page, cohort_page_size, project_page, project_page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/details', summary='Gets all details for a cohort')
async def get_cohort_details(cohort_id: str, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.get_cohort_details(cohort_id, token['user_id'])
    return {'data': data, 'status': 'SUCCESS'}
