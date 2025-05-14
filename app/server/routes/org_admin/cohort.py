from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.cohort import CohortCreationAndInvitationRequest
from app.server.services.org_admin import cohort
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/cohort/create-and-invite', summary='Creates cohorts and invites users to them')
async def create_and_invite(request: CohortCreationAndInvitationRequest, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.cohort_creation_and_invitation(request, token['user_id'])
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/list', summary='Gets all cohorts according to cohort status')
async def get_cohorts_list(cohort_status: enums.CohortStatus = enums.CohortStatus.ACTIVE, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.get_cohorts_list(token['user_id'], cohort_status)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/status/toggle', summary='Toggles the status of a cohort')
async def toggle_cohort_status(cohort_id: str, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort.toggle_cohort_status(cohort_id, token['user_id'])
    return {'data': data, 'status': 'SUCCESS'}
