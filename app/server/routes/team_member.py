from typing import Any, Optional

from fastapi import APIRouter, Body, Depends, Query

from app.server.models import team_info as team_models
from app.server.services import team_member
from app.server.static.enums import Role, TeamJoinRequestStatus, TeamMemberType
from app.server.utils.schema_util import ObjectId
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/team/invite-member', summary='Invite a member')
async def add_team_member(invite_data: team_models.TeamInvites, _token=Depends(JWTAuthUser([Role.TALENT])), team_profile_id: str = None) -> dict[str, Any]:
    """
    Invite a member to the team.

    Args:
        invite_data (team_models.TeamInvites): The data for the member invitation.
        _token (Depends(JWTAuthUser([Role.TALENT])), optional): The JWT token for authentication. Defaults to None.
        team_profile_id (str, optional): The ID of the team profile. Defaults to None.

    Returns:
        dict[str,Any]: A dictionary with the status of the invitation.
    """
    for invite in invite_data.invite_data:
        await team_member.invite_team_member(invite, _token, team_profile_id)
    return {'status': 'SUCCESS'}


@router.post('/team/invite-member/update-invite', summary='Update Invite')
async def update_invite(update_request: team_models.TeamMemberUpdateInvite, _token: Optional[str] = Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Update the invite for a team member.

    Args:
        update_request (team_models.TeamMemberUpdateInvite): The update request containing the invite information.
        _token (Optional[str], optional): The JWT authentication token. Defaults to Depends(JWTAuthUser([Role.TALENT])).

    Returns:
        dict[str,Any]: The response containing the status of the update.
    """
    await team_member.update_invite(update_request, _token)
    return {'status': 'SUCCESS'}


@router.post('/team/invite-member/validate-deep-link', summary='Validate deep link')
async def visited_invite_link(update_request: team_models.TeamMemberValidateLink) -> dict[str, Any]:
    """
    Validate deep link
    Args:
        update_request (team_models.TeamMemberValidateLink): An instance of the update request object.

    Returns:
        dict[str, Any]: A dictionary with the key 'status' and the value 'SUCCESS'.
    """
    # await team_member.update_invite(update_request)
    await team_member.validate_deep_link(update_request.token)
    return {'status': 'SUCCESS'}


@router.delete('/team/delete-member', summary='Update a member')
async def delete_member(update_team_member: team_models.TeamMemberUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Delete a member from a team.

    Args:
    - `update_team_member` (team_models.TeamMemberDB): The team member to be deleted.
    - `_token` (Depends): The authentication token.

    Returns:
    - (dict[str, Any]): A dictionary containing the status of the deletion operation.
    """
    update = team_models.TeamMemberDB(**update_team_member.model_dump())
    await team_member.delete_member(update, _token)
    return {'status': 'SUCCESS'}


# pylint: disable=too-many-arguments, too-many-positional-arguments
@router.get('/team/members', summary='Gets all the members for a team.')
async def get_team_members_handler(project_id: str, team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Gets all the members for a team.

    Args:
        project_id (str): The ID of the project.
        team_id (str): The ID of the team.
        search_text (Optional[str], optional): The text to search for in the members. Defaults to None.
        page (int, optional): The page number to retrieve. Defaults to 1.
        page_size (int, optional): The number of members to retrieve per page. Defaults to 10.
        token (Depends, optional): The token for authentication. Defaults to Depends(JWTAuthUser([Role.TALENT])).

    Returns:
        dict[str,Any]: A dictionary containing the data and status of the operation.
    """
    # pylint: disable=too-many-arguments
    data = await team_member.get_team_members(project_id, team_id, search_text, page, page_size, token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/best-talents', summary='Get best talents for a team')
async def get_best_talents(team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Get the best talents for a team.

    Parameters:
        team_id (str): The ID of the team.
        search_text (str, optional): The text to search for talents. Default is None.
        page (int, optional): The page number. Default is 1.
        page_size (int, optional): The number of items per page. Default is 10.
        _token: An authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the operation.
    """
    data = await team_member.get_best_talents(team_id, search_text, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/favourite-talents', summary='Get favourite talents of a team')
async def get_favourite_talents(team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Get favourite talents of a team.

    Parameters:
        team_id (str): The ID of the team.
        search_text (Optional[str]): The text to search for talents (default: None).
        page (int): The page number (default: 1).
        page_size (int): The size of each page (default: 10).
        _token (Depends): The authentication token (default: Depends(JWTAuthUser([Role.TALENT]))).

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the request.
    """
    data = await team_member.get_favourite_talents(team_id, search_text, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/team/alma-mater-talents', summary='Get alma-mater talents of a team')
async def get_alma_mater_talents(team_id: str, search_text: Optional[str] = None, page: int = 1, page_size: int = 10, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Get alma-mater talents of a team.

    Args:
        team_id (str): The ID of the team.
        search_text (Optional[str], optional): The search text to filter talents. Defaults to None.
        page (int, optional): The page number to retrieve. Defaults to 1.
        page_size (int, optional): The number of talents per page. Defaults to 10.
        _token (Depends(JWTAuthUser([Role.TALENT])), optional): The JWT authorization token. Defaults to Depends(JWTAuthUser([Role.TALENT])).

    Returns:
        dict[str, Any]: A dictionary containing the retrieved data and the status.
    """
    data = await team_member.get_alma_mater_talents(team_id, search_text, page, page_size, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/team/send-invitations', summary='Send invitations')
async def send_invitations(
    team_id: ObjectId = Query(),
    talent_ids: list[str] = Body(default=[], description='Required for notifications.'),
    # redirect_url: str = Body(default=''),
    message: Optional[str] = Body(default=''),
    _token=Depends(JWTAuthUser([Role.TALENT])),
) -> dict[str, Any]:
    """
    Send invitations.

    Args:
        team_id (str): The ID of the team.
        talent_ids (list[str]): The list of talent IDs for notifications. Default is an empty list.
        redirect_url (str): The redirect URL. Default is an empty string.
        message (Optional[str]): The message. Default is an empty string.
        _token: The JWT authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the status of the operation.

    Summary:
        This function sends invitations to talents to join a team. It requires the team ID and talent IDs for notifications.
        The redirect URL and an optional message can also be provided. The function returns a dictionary with the status of the operation.
    """
    # await team_member.send_invitations(team_id, talent_ids, redirect_url, message, _token)
    await team_member.send_invitations(team_id, talent_ids, message, _token)
    return {'status': 'SUCCESS'}


@router.get('/team/get-invitation/{invitation_id}', summary='Get team invitation details')
async def get_invitation(invitation_id: str, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Get team invitation details.

    Args:
        invitation_id (str): The ID of the team invitation.
        _token (Depends(JWTAuthUser([Role.TALENT]))): The authentication token.

    Returns:
        dict[str,Any]: A dictionary containing the invitation data and status.
    """
    data = await team_member.get_invitation(invitation_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/teams/join-request', summary='Create team join request')
async def create_team_join_request(params: team_models.JoinRequest, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Create team join request.

    Args:
        params (team_models.JoinRequest): The parameters for creating a team join request.
        _token (Dependency): The JWT authentication token.

    Returns:
        dict[str, Any]: The response data and status.

    Summary:
        Create team join request.
    """

    data = await team_member.create_team_join_request(params, _token)

    return {'data': data, 'status': 'SUCCESS'}


@router.put('/teams/join-request', summary='Update team join request status')
async def update_team_join_request_status(request_id: str = Body(), request_status: TeamJoinRequestStatus = Body(), _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Update the status of a team join request.

    Args:
        request_id (str): The ID of the join request.
        request_status (TeamJoinRequestStatus): The new status of the join request.
        _token: The JWT token passed by the client.

    Returns:
        dict[str, Any]: A dictionary containing the updated data and status.
    """
    data = await team_member.change_team_join_request_status(request_id, request_status, _token)

    return {'data': data, 'status': 'SUCCESS'}


@router.put('/team/member_type', summary='Update team member type')
async def update_member_type(team_id: str, user_id: str, member_type: TeamMemberType, _token=Depends(JWTAuthUser([Role.TALENT]))) -> dict[str, Any]:
    """
    Update team member type.

    Args:
        team_id (str): The ID of the team.
        user_id (str): The ID of the user.
        member_type (TeamMemberType): The new member type.
        _token: The JWT token passed by the client.

    Returns:
        dict[str, Any]: A dictionary containing the updated data and status.
    """
    data = await team_member.update_member_type(user_id, team_id, member_type)

    return {'data': data, 'status': 'SUCCESS'}
