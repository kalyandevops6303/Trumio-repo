from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.invitations import CreateRequest
from app.server.services import requests
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/requests', summary='Creates new requests.')
async def create_requests_handler(params: CreateRequest, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:

    data = await requests.create_requests(params, team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.put('/requests/{request_id}', summary='Accepts / Rejects a request by ID.')
async def update_request_handler(request_id: str, action: enums.RequestAction, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:

    data = None

    if action == enums.RequestAction.ACCEPT.value:
        data = await requests.accept_request(request_id, team_id, token)
    elif action == enums.RequestAction.REJECT.value:
        data = await requests.reject_request(request_id, team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/requests/validation', summary='Validates a request by token.')
async def validate_request_token_handler(request_token: str) -> dict[str, Any]:

    data = await requests.validate_request_token(request_token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/requests/{request_id}', summary='Gets a request by ID.')
async def get_request_handler(request_id: str, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:

    data = await requests.get_request(request_id, token)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/requests/sent', summary='Gets sent requests.')
async def get_sent_requests_handler(
    project_id: Optional[str] = None, team_id: Optional[str] = None, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))
) -> dict[str, Any]:

    data = await requests.get_sent_requests(project_id, team_id, page, page_size, token)

    return {'data': data, 'status': 'SUCCESS'}
