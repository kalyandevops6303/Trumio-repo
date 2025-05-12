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
