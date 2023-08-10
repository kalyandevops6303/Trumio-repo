import asyncio
from datetime import timedelta
from typing import Any, Optional

import jwt
from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models import invitations as invitation_models
from app.server.models import team_info as team_models
from app.server.models.fcm import NotificationDB
from app.server.services import talent_onboarding, users
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.static.enums import Entity, InvitationStatus, InvitationType, NotificationPriority, TeamMemberStatusChange, UserStatus
from app.server.utils import template_util, token_util
from app.server.vendor.email import send_email
from app.server.vendor.fcm import send as send_push_notification


async def get_team(team_id: str, validate_only=False) -> Optional[dict[str, Any]]:
    """
    Retrieves team information based on the provided team ID.

    Parameters:
        team_id (str): The ID of the team to retrieve information for.
        validate_only (bool, optional): If True, the function will only validate the existence of the team without returning the team information. Defaults to False.

    Returns:
        dict[str, Any]: A dictionary containing the team information.

    Raises:
        HTTPException: Raised if the team does not exist.
    """
    team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': team_id})
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)

    if validate_only:
        return None
    return team


async def get_team_member(user_id: str, team_id: str, custom_exception: str = None, raise_exception: bool = True, validate_only: bool = False):
    """
    Retrieves a team member based on the provided user ID and team ID.

    Args:
        user_id (str): The ID of the user.
        team_id (str): The ID of the team.
        custom_exception (str, optional): A custom exception message. Defaults to None.
        raise_exception (bool, optional): Indicates whether to raise an exception if the team member is not found. Defaults to True.
        validate_only (bool, optional): Indicates whether to only validate the existence of the team member without returning it. Defaults to False.
        raise_exception_if_found (bool, optional): Indicates whether to raise an exception if the team member is found. Defaults to False.

    Returns:
        The team member if found, or None if not found.
    """
    team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'user_id': user_id})
    if raise_exception:
        if not custom_exception:
            custom_exception = localization.EXCEPTION_TEAM_MEMBER_NOT_FOUND

        if custom_exception in [localization.EXCEPTION_TEAM_MEMBER_NOT_FOUND, localization.EXCEPTION_ONLY_TEAM_MEMBER_ACCESS]:
            if not team_member:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=custom_exception)
        elif custom_exception == localization.EXCEPTION_TEAM_MEMBER_ALREADY_EXISTS:
            if team_member:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=custom_exception)

    if validate_only:
        return None
    return team_member


async def add_team_member(user_id: str, team_id: str):
    """
    Add a team member to the specified team.

    Parameters:
        user_id (str): The ID of the user to be added as a team member.
        team_id (str): The ID of the team to which the user will be added.

    Returns:
        None
    """
    # create team member
    team_member_obj = {'user_id': user_id, 'team_id': team_id}

    await core_service.create_one(Collections.TEAM_MEMBERS, data=team_member_obj)


async def generate_deep_link(redirect_url: Optional[str], variables_dict: dict[str, Any]):
    """
    Generates a deep link using the given redirect URL and variables dictionary.

    Args:
        redirect_url (str): The URL to redirect to.
        variables_dict (dict): A dictionary containing variables to include in the deep link.

    Returns:
        tuple: A tuple containing the generated deep link and the expiration timestamp.
    """
    jwt_token, expires_at = token_util.create_jwt_token(payload=variables_dict, expires_delta=timedelta(hours=1))
    deep_link = f'{redirect_url}?data={jwt_token}'
    return deep_link, expires_at


async def validate_deep_link(link_token):
    """
    Validates a deep link by verifying the provided link token.

    Parameters:
        link_token (str): The link token to be validated.

    Returns:
        Any: The decoded data from the link token.

    Raises:
        HTTPException: If the link token is expired or invalid.
    """
    try:
        decoded_data = token_util.verify_jwt_token(link_token)
        return decoded_data
    # TODO - this needs to be done in token_util instead
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_TOKEN_EXPIRED) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_TOKEN_INVALID) from exc


async def get_invite_obj(invite_request: team_models.TeamMemberInviteRequest, _token, team_profile_id: str = None):
    """
    Generate the invite object for a team member invite request.

    :param invite_request: The team member invite request object.
    :type invite_request: team_models.TeamMemberInviteRequest
    :param _token: The token object.
    :param team_profile_id: The ID of the team profile.
    :type team_profile_id: str, optional
    :return: The invite object.
    :rtype: dict
    """
    # TODO - change _id to user_id and add team_id
    invited_by = {}
    if team_profile_id:
        invited_by = {'entity': Entity.TEAM, 'team_id': team_profile_id, 'user_id': _token['user_id']}
    else:
        invited_by = {'entity': Entity.TALENT, 'user_id': _token['user_id']}

    user_status = UserStatus.UNREGISTERED if invite_request.email else UserStatus.REGISTERED

    invitee = {'entity': Entity.TALENT, 'user_id': invite_request.user_id if invite_request.user_id else ''}

    invite_obj = {
        'invitation_for': {'team_id': invite_request.team_id, 'invitation_type': InvitationType.TEAM},
        'invitation_by': invited_by,
        'user_status': user_status,
        'invitation_to': invitee,
        'invitation_message': invite_request.message,
        'invitation_status': InvitationStatus.PENDING,
        'redirect_url': invite_request.redirect_url,
    }
    return invite_obj


async def notify_invite(invite_request, _token, invite_obj, deep_link):
    """
    Asynchronously notifies the invitee about an invitation.

    Args:
        invite_request (Any): The invite request object.
        _token (Any): The token object.
        invite_obj (Any): The invite object.
        deep_link (Any): The deep link.

    Returns:
        None
    """
    invited_by = await talent_onboarding.get_talent(_token['user_id'])
    invited_by = invited_by['first_name'] + invited_by['last_name']
    team_name = await get_team(invite_request.team_id)
    team_name = team_name['name']

    template_body = await template_util.get_template(
        'app/server/templates/invite_team_member.html', message=invite_obj['invitation_message'], invited_by=invited_by, team=team_name, invite_link=deep_link
    )

    if invite_request.user_id and not invite_request.email:
        invite_request.email = await users.get_user({'_id': invite_request.user_id}, raise_exception=True)
        invite_request.email = invite_request.email.get('email')

    asyncio.create_task(send_email(recipients=[invite_request.email], subject='Trumio Team Invitation', body=template_body, is_html=True))

    if invite_request.user_id:
        notification_data = {
            'priority': NotificationPriority.PRIORITY_1.value,
            'topic': f'u{invite_request.user_id}',
            'title': 'Team Invite',
            'message': f'Invitation to join the team : {team_name}',
            'custom_payload': {},
        }
        notification_data = NotificationDB(**notification_data).dict()
        asyncio.create_task(send_push_notification(title='Team Invite', message=f'Invited to join the team : {team_name}', topic=f'{invite_request.user_id}'))
        await core_service.create_one(Collections.NOTIFICATIONS, notification_data)


async def validate_invite_data(invite_data, _token, update_request):
    """
    Validate the invite data for a given invitation.

    Parameters:
        invite_data (dict): The invite data to be validated.
        _token (dict): The token for authentication.
        update_request (UpdateRequest): The update request for the invitation.

    Returns:
        dict: The validated invite data.

    Raises:
        HTTPException: If the invite data is not found or the status change is not allowed.
    """
    invite_data = await core_service.read_one(Collections.INVITATIONS, data_filter={'_id': invite_data['_id']})
    if not invite_data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INVITE_NOT_FOUND)

    if update_request.user_id:
        # if previously UNREGISTERED user registered, user_id needs to be updated in the invite_data
        if not invite_data['invitation_to'].get('user_id'):
            invite_data['invitation_to']['user_id'] = update_request.user_id

    if invite_data['invitation_to'].get('user_id') and _token:
        if invite_data['invitation_to']['user_id'] != _token['user_id']:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_STATUS_CHANGE_NOT_ALLOWED)
    if not invite_data['invitation_to'].get('user_id') and update_request.status != InvitationStatus.VISITED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_USER_ID_REQUIRED)

    return invite_data


async def invite_team_member(invite_request: team_models.TeamMemberInviteRequest, _token, redirect_url, team_profile_id: str = None):
    """
    Invite a team member to join a team.

    :param invite_request: The request object containing the details of the team member to be invited.
    :type invite_request: team_models.TeamMemberInviteRequest
    :param _token: The token used for authentication.
    :type _token: any
    :param team_profile_id: The ID of the team profile.
    :type team_profile_id: str, optional
    :return: A dictionary with a message indicating that the invitation is sent.
    :rtype: dict
    """
    invite_request.redirect_url = redirect_url
    if invite_request.user_id:
        await talent_onboarding.get_talent(invite_request.user_id, validate_only=True)
        # check if team member already exists
        user_id = str(invite_request.user_id)
        await get_team_member(user_id=user_id, team_id=invite_request.team_id, validate_only=True, raise_exception=True, custom_exception=localization.EXCEPTION_TEAM_MEMBER_ALREADY_EXISTS)
    elif invite_request.email:
        talent = await users.get_user({'email': invite_request.email})
        if talent:
            await get_team_member(user_id=talent['_id'], team_id=invite_request.team_id, validate_only=True, raise_exception=True, custom_exception=localization.EXCEPTION_TEAM_MEMBER_ALREADY_EXISTS)
        invite_request.user_id = talent['_id']

    await get_team(invite_request.team_id, validate_only=True)

    if (team_profile_id is not None) and (team_profile_id != invite_request.team_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_ONLY_TEAM_MEMBER_ACCESS)
    await get_team_member(_token['user_id'], invite_request.team_id, validate_only=True, raise_exception=True, custom_exception=localization.EXCEPTION_ONLY_TEAM_MEMBER_ACCESS)

    invite_obj = await get_invite_obj(invite_request, _token, team_profile_id)
    invite_obj = invitation_models.InvitationCreateDB(**invite_obj)

    invite_obj = await core_service.create_one(Collections.INVITATIONS, invite_obj)

    deep_link, expires_at = await generate_deep_link(invite_request.redirect_url, invite_obj)
    invite_obj['expires_at'] = expires_at
    await notify_invite(invite_request, _token, invite_obj, deep_link)
    return {'message': 'Invitation is sent'}


async def update_invite(update_request: team_models.TeamMemberUpdateInvite, _token=None):
    """
    Updates an invite based on the provided update request.

    Args:
        update_request (team_models.TeamMemberUpdateInvite): The update request containing the new invite information.
        _token: The token.

    Raises:
        HTTPException: If the status change is not allowed.

    Returns:
        None
    """
    invite_data = await validate_deep_link(update_request.token)

    invite_data = await validate_invite_data(invite_data, _token, update_request)

    allow_statuses = TeamMemberStatusChange.get_allowed_changes(invite_data['invitation_status'])
    if update_request.status not in allow_statuses:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_STATUS_CHANGE_NOT_ALLOWED)

    update_obj = {'invitation_status': update_request.status}
    if update_request.user_id:
        update_obj['invitee']['_id'] = update_request.user_id

    await core_service.update_one(Collections.INVITATIONS, data_filter={'_id': invite_data['_id']}, update={'$set': update_obj})

    # leaving UNREGISTERED as user_status as it is as discussed

    if update_request.status == InvitationStatus.ACCEPTED:
        await add_team_member(invite_data['invitee']['user_id'], invite_data['invited_for']['team_id'])


async def delete_member(update_team_member: team_models.TeamMemberDB, _token):
    """
    Deletes a team member from the database.

    Args:
        update_team_member (team_models.TeamMemberDB): The team member to be deleted.
        _token (Any): The token used for authorization.

    Raises:
        TalentNotFoundError: If the talent does not exist.
        TeamNotFoundError: If the team does not exist.
        TeamMemberNotFoundError: If the team member does not exist.
        OnlyTeamMemberAccessError: If the person trying to delete is not a team member.

    Returns:
        None
    """
    # TODO - can creator remove himself from the team?

    # validate that talent exists
    await talent_onboarding.get_talent(update_team_member.user_id, validate_only=True)

    # validate that team exists
    await get_team(update_team_member.team_id, validate_only=True)

    team_member = await get_team_member(user_id=update_team_member.user_id, team_id=update_team_member.team_id, raise_exception=True, custom_exception=localization.EXCEPTION_TEAM_MEMBER_NOT_FOUND)

    # validate person who is trying to delete, should be a member of the team
    await get_team_member(user_id=_token['user_id'], team_id=update_team_member.team_id, raise_exception=True, custom_exception=localization.EXCEPTION_ONLY_TEAM_MEMBER_ACCESS)

    await core_service.delete_one(Collections.TEAM_MEMBERS, data_filter={'_id': team_member['_id']})


async def get_all_teams_members_paginated(team_id, page, page_size, search_name):
    """
    Retrieves all team members paginated.

    Args:
        team_id (str): The ID of the team.
        page (int): The page number.
        page_size (int): The number of items per page.
        search_name (str): The name to search for.

    Returns:
        dict: The paginated team members data.
    """
    # validate team_id
    await get_team(team_id, validate_only=True)

    # Build the aggregation pipeline
    pipelines = []

    # Match team_id
    filter_dict = {'$match': {'team_id': team_id}}

    # Lookup talent_info collection using user_id
    lookup_talent_info = {'$lookup': {'from': 'talent_info', 'let': {'user_id': '$user_id'}, 'pipeline': [{'$match': {'$expr': {'$eq': ['$user_id', '$$user_id']}}}], 'as': 'talent_info'}}

    # Add search_name match stage if search_name is provided
    if search_name:
        search_match = {'$match': {'$or': [{'first_name': {'$regex': search_name, '$options': 'i'}}, {'last_name': {'$regex': search_name, '$options': 'i'}}]}}
        lookup_talent_info['$lookup']['pipeline'].append(search_match)

    # Unwind talent_info
    unwind_talent_details = {'$unwind': '$talent_info'}

    # Lookup role collection using role field in talent_info
    lookup_role = {'$lookup': {'from': 'roles', 'localField': 'talent_info.role', 'foreignField': '_id', 'as': 'talent_info.role_info'}}

    # Unwind role_info
    unwind_role_details = {'$unwind': '$talent_info.role_info'}

    # Add fields to the document
    add_fields_stage = {
        '$addFields': {
            'role': '$talent_info.role_info.name',
            'user_id': '$talent_info.user_id',  # Exclude the _id field from the result
            'first_name': '$talent_info.first_name',
            'last_name': '$talent_info.last_name',
        }
    }

    # Project the desired fields
    project_stage = {'$project': {'role': 1, 'created_at': 1, 'first_name': 1, 'last_name': 1, 'user_id': 1}}

    # Add all stages to the pipeline
    pipelines.extend([filter_dict, lookup_talent_info, unwind_talent_details, lookup_role, unwind_role_details, add_fields_stage, project_stage])

    # Query the database using the aggregation pipeline
    data = await core_service.query_read(Collections.TEAM_MEMBERS, aggregate=pipelines, page=page, page_size=page_size, paging_data=True)
    return data
