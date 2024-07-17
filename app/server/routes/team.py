from typing import Any, Optional

from fastapi import APIRouter, Body, Depends

from app.server.models.custom_types import EmailStr
from app.server.models.team_info import TeamInfoCreateRequest, TeamInfoDraftCreateRequest, TeamInfoUpdateRequest
from app.server.services import team
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/team/create', summary='Creates a new team')
async def create_team(params: TeamInfoCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT])), team_id: Optional[str] = None) -> dict[str, Any]:
    """
    Creates a new team.

    Args:
        params (TeamInfoCreateRequest): The team information for the new team.
        _token: The JWT token for authentication.

    Returns:
        dict[str, Any]: The response containing the created team data and status.
    """
    # Create the team using the provided parameters and token
    data = await team.create_team(params, _token, team_id)

    # Return the response
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/team/update', summary='Updates a team')
async def update_team(params: TeamInfoUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Updates a team with the provided parameters.

    Args:
        params (TeamInfoUpdateRequest): The parameters to update the team.
        _token (str): The JWT token for authentication.

    Returns:
        dict[str, Any]: The response containing the updated team data and status.
    """
    # Call the update_team function with the provided parameters and token
    data = await team.update_team(params, _token)

    # Return the response containing the updated team data and status
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/team/draft')
async def delete_draft_team(team_id: str, token: dict[str, Any] = Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:

    data = await team.delete_draft_team(team_id, token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/team/draft/check')
async def check_draft_team(team_type: str = None, token: dict[str, Any] = Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:

    data = await team.check_draft_team(token, team_type)

    return {'status': 'SUCCESS', 'data': data}


@router.post('/team/draft/save')
async def save_draft_team(request: TeamInfoDraftCreateRequest, token: dict[str, Any] = Depends(JWTAuthUser([Role.TALENT])), team_id: Optional[str] = None) -> dict[str, Any]:

    data = await team.save_draft_team(request, token, team_id)

    return {'status': 'SUCCESS', 'data': data}


# add auth
@router.get('/team', summary='Gets a team by ID')
async def get_team(team_id: str, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Gets a team by ID.

    Parameters:
        team_id (str): The ID of the team.
        _token (Depends): The JWT authentication token for the user.

    Returns:
        dict[str, Any]: A dictionary containing the team data and status.
    """
    data = await team.get_team(team_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/all', summary='Gets all teams (Paginated)')
async def get_all_teams(page: int = 1, page_size: int = 10, search_query: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Retrieves all teams in a paginated manner.

    Args:
        page (int): The page number to retrieve. Defaults to 1.
        page_size (int): The number of teams to retrieve per page. Defaults to 10.
        search_query (Optional[str]): A search query to filter teams. Defaults to None.
        _token: An authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved teams and the status of the operation.
    """
    # TODO - what is the roles for auth?
    data = await team.get_all_teams_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/by-talent', summary='Gets all teams (Paginated)')
async def get_teams_by_talent(talent_id: str, page: int = 1, page_size: int = 10, search_query: Optional[str] = None, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Gets all teams (Paginated)

    Parameters:
        talent_id (str): The ID of the talent.
        page (int): The page number to retrieve (default: 1).
        page_size (int): The number of items per page (default: 10).
        search_query (Optional[str]): The optional search query string (default: None).
        _token: The JWT authentication token.

    Returns:
        dict[str, Any]: The dictionary containing the data and status of the response.
    """
    # TODO - what is the roles for auth?
    data = await team.get_teams_by_talent(talent_id=talent_id, page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/team/delete', summary='Deletes a team')
async def delete_team(team_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Deletes a team.

    Args:
        team_id (str): The ID of the team to delete.
        _token (Depends): The token for authentication. Defaults to JWTAuthUser([Role.TALENT, Role.SUPER_ADMIN])).

    Returns:
        dict[str, Any]: A dictionary with the status of the deletion.
    """
    await team.delete_team(team_id)
    return {'status': 'SUCCESS'}


@router.post('/club/email/create-otp', summary='Creates a new OTP for email verification')
async def create_email_otp(email: EmailStr = Body(), token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Creates a new OTP for email verification.

    Args:
        request (EmailCreateRequest): The email information for the new OTP.
        _token: The JWT token for authentication.

    Returns:
        dict[str, Any]: The response containing the created OTP data and status.
    """
    # Create the OTP using the provided parameters and token
    data = await team.create_email_otp(email, token)

    # Return the response
    return {'message': data, 'status': 'SUCCESS'}
