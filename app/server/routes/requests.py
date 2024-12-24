from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.server.models.auth import ValidateTokenRequest
from app.server.models.invitations import CreateRequest
from app.server.services import requests
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()
router_v2 = APIRouter()


@router.post('/requests', summary='Creates new requests.')
async def create_requests_handler(params: CreateRequest, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Creates new requests.

    ### Args:
    - **params**: The parameters for creating the requests.
    - **team_id**: The team ID for the requests. Defaults to None.
    - **token**: The authentication token for the user. Defaults to JWTAuthUser.
    ### Returns:
    - A dictionary containing the status and data of the created requests.
    """

    data = await requests.create_requests(params, team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.put('/requests/{request_id}', summary='Accepts / Rejects a request by ID.')
async def update_request_handler(request_id: str, action: enums.RequestAction, team_id: Optional[str] = None, token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Accepts / Rejects a request by ID.

    ### Args:
    - **request_id**: The ID of the request.
    - **action**: The action to take on the request.
    - **team_id**: The ID of the team associated with the request. Defaults to None.
    - **token**: The authentication token. Defaults to JWTAuthUser with Talent role.
    ### Returns:
    - A dictionary containing the status and data of the request.
    """

    data = None

    if action == enums.RequestAction.ACCEPT.value:
        data = await requests.accept_request(request_id, team_id, token)
    elif action == enums.RequestAction.REJECT.value:
        data = await requests.reject_request(request_id, team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/requests/validation', summary='Validates a request by token.')
async def validate_request_token_handler(request_token: str) -> dict[str, Any]:
    """
    Validates a request by token.

    ### Args:
    - **request_token**: The token used to validate the request.
    ### Returns:
    - A dictionary containing the status and data of the validation.
    """

    data = await requests.validate_request_token(request_token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/requests/{request_id}', summary='Gets a request by ID.')
async def get_request_handler(request_id: str, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Gets a request by ID.

    ### Args:
    - **request_id**: The ID of the request.
    - **token**: The JWT token used for authentication. Defaults to the token provided by the JWTAuthUser dependency.
    ### Returns:
    - A dictionary containing the request data and the status of the operation.
    """

    data = await requests.get_request(request_id, token)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/requests', summary='Gets all requests')
async def get_all_requests_handler(
    project_id: Optional[str] = None,
    team_id: Optional[str] = None,
    received: bool = Query(default=False),
    page: int = 1,
    page_size: int = 10,
    token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT])),
) -> dict[str, Any]:
    # pylint: disable=too-many-arguments
    if received:
        data = await requests.get_all_received_requests(team_id, page, page_size, token)
    else:
        data = await requests.get_all_sent_requests(project_id, team_id, page, page_size, token)

    return {'data': data, 'status': 'SUCCESS'}


@router_v2.post('/requests/validation', summary='Validates a request by token.')
async def validate_request_token_handler_v2(request: ValidateTokenRequest) -> dict[str, Any]:
    data = await requests.validate_request_token(request.request_token)

    return {'status': 'SUCCESS', 'data': data}


@router_v2.post('/requests/user/check', summary='Checks if a user exists.')
async def check_logged_user_with_invitation_token(request: ValidateTokenRequest, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    data = await requests.check_logged_user_with_invitation_token(request.request_token, token['user_id'])

    return {'status': 'SUCCESS', 'data': data}
