from typing import Any

from fastapi import APIRouter, Depends

from app.response_schemas import cohort_users
from app.server.services.org_admin import cohort_users as cohort_users_service
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/cohort/talents', summary='Gets all talents in a cohort', responses=cohort_users.json_response_schemas['cohort_talents_response_schema.json'])
async def get_cohort_talents(cohort_id: str, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort_users_service.get_cohort_talents(cohort_id, token['user_id'], page, page_size)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/cohort/clients', summary='Gets all clients in a cohort', responses=cohort_users.json_response_schemas['cohort_clients_response_schema.json'])
async def get_cohort_clients(cohort_id: str, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await cohort_users_service.get_cohort_clients(cohort_id, token['user_id'], page, page_size)
    return {'data': data, 'status': 'SUCCESS'}
