# mypy: ignore-errors
# pylint: skip-file

import asyncio
import re
from datetime import timedelta
from typing import Any, Optional

import jwt
from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.config import config
from app.server.models import invitations as invitation_models
from app.server.models import team_info as team_models
from app.server.models.fcm import NotificationDB
from app.server.services import education_institutes, talent_onboarding, users
from app.server.services.validations import check_admin_for_team, check_team_member
from app.server.static import aggregate, constants, enums, localization
from app.server.static.collections import Collections
from app.server.static.enums import Entity, InvitationStatus, InvitationType, TeamMemberStatusChange, UserStatus
from app.server.utils import token_util
from app.server.vendor.fcm import send as send_push_notification
from app.server.vendor.notification.master import Notification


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

    return None if validate_only else team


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


async def add_team_member(user_id: str, team_id: str, member_type: enums.TeamMemberType = enums.TeamMemberType.MEMBER):
    """
    Add a team member to the specified team.

    Parameters:
        user_id (str): The ID of the user to be added as a team member.
        team_id (str): The ID of the team to which the user will be added.

    Returns:
        None
    """
    # create team member
    team_member_obj = {'user_id': user_id, 'team_id': team_id, 'member_type': member_type}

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
    jwt_token, expires_at = token_util.create_jwt_token(payload=variables_dict, expires_delta=timedelta(minutes=config.GENERATE_DEEP_LINK_VALIDITY))
    deep_link = f'{redirect_url}?data={jwt_token}&invite_id={variables_dict["_id"]}'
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
    invitation_by = {}
    if team_profile_id:
        invitation_by = {'entity': Entity.TEAM, 'team_id': team_profile_id, 'user_id': _token['user_id']}
    else:
        invitation_by = {'entity': Entity.TALENT, 'user_id': _token['user_id']}

    user_status = UserStatus.UNREGISTERED if invite_request.email else UserStatus.REGISTERED

    invitee = {'entity': Entity.TALENT, 'user_id': invite_request.user_id if invite_request.user_id else ''}

    invite_obj = {
        'invitation_for': {'team_id': invite_request.team_id, 'invitation_type': InvitationType.TEAM},
        'invitation_by': invitation_by,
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
    invitation_by = await talent_onboarding.get_talent(_token['user_id'])
    invitation_by = invitation_by['first_name'] + invitation_by['last_name']
    team_name = await get_team(invite_request.team_id)
    team_name = team_name['name']

    # template_body = await template_util.get_template(
    #     'app/server/templates/invite_team_member.html', message=invite_obj['invitation_message'], invitation_by=invitation_by, team=team_name, invite_link=deep_link
    # )

    if invite_request.user_id and not invite_request.email:
        invite_request.email = await users.get_user({'_id': invite_request.user_id}, raise_exception=True)
        invite_request.email = invite_request.email.get('email')

    notification = Notification(
        notification_type='TEAM_INVITATION_REQUEST', to_entity_emails=[invite_request.email], metadata={'team_name': team_name, 'user_name': invitation_by, 'request_id': invite_obj['_id']}
    )
    notification.send_background_notifications()
    # asyncio.create_task(send_email(recipients=[invite_request.email], subject='Trumio Team Invitation', body=template_body, is_html=True))
    # parsed_url = urllib.parse.urlparse(deep_link)
    # query_parameters = urllib.parse.parse_qs(parsed_url.query)
    # token = query_parameters.get('data', [])[0]
    if invite_request.user_id:
        notification = Notification(
            notification_type='TEAM_INVITATION_REQUEST', to_entity_ids=invite_request.user_id, metadata={'team_name': team_name, 'user_name': invitation_by, 'request_id': invite_obj['_id']}
        )
        notification.send_background_notifications()
        # notification_data = {
        #     'priority': NotificationPriority.PRIORITY_1.value,
        #     'topic': f'u{invite_request.user_id}',
        #     'title': 'Team Invite',
        #     'status': enums.NotificationStatus.UNREAD.value,
        #     'message': f'Invitation to join the team : {team_name}',
        #     'custom_payload': {'invitation_id': invite_obj['_id'], 'token': token},
        # }
        # notification_data = NotificationDB(**notification_data).dict()
        # asyncio.create_task(send_push_notification(title='Team Invite', message=f'Invited to join the team : {team_name}', topic=f'{invite_request.user_id}'))
        # await core_service.create_one(Collections.NOTIFICATIONS, notification_data)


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
        if invite_data['invitation_to']['user_id'] != _token['user_id'] and invite_data['user_status'] == enums.UserStatus.REGISTERED.value:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_STATUS_CHANGE_NOT_ALLOWED)
    if not invite_data['invitation_to'].get('user_id') and update_request.status:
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
        user_details = await users.get_user({'_id': user_id})
        invite_request.email = user_details['email']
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
    print('token:', deep_link)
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

    # checking if invitation exists
    invitation = await core_service.read_one(Collections.INVITATIONS, data_filter={'_id': invite_data['_id']})
    if not invitation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INVITE_NOT_FOUND)

    if invitation['invitation_to']['user_id'] != _token['user_id'] and invitation['user_status'] == enums.UserStatus.REGISTERED.value:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=localization.EXCEPTION_STATUS_CHANGE_NOT_ALLOWED)

    invite_data = await validate_invite_data(invite_data, _token, update_request)

    update_obj = {}

    if update_request.status:
        allow_statuses = TeamMemberStatusChange.get_allowed_changes(invite_data['invitation_status'])
        if update_request.status not in allow_statuses:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_STATUS_CHANGE_NOT_ALLOWED)

        update_obj = {'invitation_status': update_request.status}
        if update_request.user_id:
            update_obj['invitation_to'] = {'user_id': update_request.user_id}
            update_obj['user_status'] = UserStatus.REGISTERED
        else:
            update_obj['invitation_to'] = {'user_id': invite_data['invitation_to']['user_id']}
    else:
        update_obj['has_visited'] = True

    await core_service.update_one(Collections.INVITATIONS, data_filter={'_id': invite_data['_id']}, update={'$set': update_obj})

    if update_request.status == InvitationStatus.ACCEPTED:
        await add_team_member(update_obj['invitation_to']['user_id'], invite_data['invitation_for']['team_id'])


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
    team_details = await get_team(update_team_member.team_id)

    if team_details.get('team_type') == enums.TeamType.CLUB.value:
        await check_admin_for_team(update_team_member.team_id, _token['user_id'])

    team_member = await get_team_member(user_id=update_team_member.user_id, team_id=update_team_member.team_id, raise_exception=True, custom_exception=localization.EXCEPTION_TEAM_MEMBER_NOT_FOUND)
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'bid_by.entity_id': update_team_member.team_id, 'status': {'$ne': enums.BidStatus.REJECTED.value}}},
        {'$unwind': {'path': '$workers', 'preserveNullAndEmptyArrays': True}},
        {'$match': {'workers.user_id': update_team_member.user_id, 'workers.accepted_date': {'$ne': 0}}},
        {'$lookup': {'from': Collections.PROJECTS, 'localField': 'project_id', 'foreignField': '_id', 'as': 'bid_project'}},
        {'$unwind': {'path': '$bid_project', 'preserveNullAndEmptyArrays': True}},
        {'$match': {'bid_project.is_deleted': False, 'bid_project.status': {'$ne': enums.ProjectLevel1Status.COMPLETED}}},
    ]
    team_member_in_project = await core_service.query_read(Collections.BIDS, aggregate_query)
    if team_member_in_project:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_TEAM_MEMBER_ENGAGED)
    # validate person who is trying to delete, should be a member of the team
    await get_team_member(user_id=_token['user_id'], team_id=update_team_member.team_id, raise_exception=True, custom_exception=localization.EXCEPTION_ONLY_TEAM_MEMBER_ACCESS)

    await core_service.delete_one(Collections.TEAM_MEMBERS, data_filter={'_id': team_member['_id']})


async def get_team_members(project_id: str, team_id: str, search_text: Optional[str], page: int, page_size: int, token: dict[str, Any]) -> dict[str, Any]:
    existing_project = await core_service.read_one(Collections.PROJECTS, data_filter={'_id': project_id, 'is_deleted': False})
    if not existing_project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_PROJECT_NOT_FOUND)

    user_id = token['user_id']
    await check_for_team_member(user_id, team_id)

    total_project_proficieny = len(existing_project['proficiency']['skills'] + existing_project['proficiency']['tools'])

    team_members_query: list[dict[str, Any]] = [
        {'$match': {'team_id': team_id, 'is_deleted': False}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'user_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
        {'$unwind': {'path': '$talent_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_ROLES, 'foreignField': '_id', 'localField': 'talent_details.role', 'as': 'talent_details.role'}},
        {'$unwind': {'path': '$talent_details.role', 'preserveNullAndEmptyArrays': True}},
        {
            '$addFields': {
                'skill_matches': {
                    '$size': {
                        '$ifNull': [
                            {'$filter': {'input': {'$ifNull': ['$talent_details.expertise.skills', []]}, 'as': 'skill', 'cond': {'$in': ['$$skill', existing_project['proficiency']['skills']]}}},
                            [],
                        ]
                    }
                },
                'tool_matches': {
                    '$size': {
                        '$ifNull': [
                            {'$filter': {'input': {'$ifNull': ['$talent_details.expertise.tools', []]}, 'as': 'tool', 'cond': {'$in': ['$$tool', existing_project['proficiency']['tools']]}}},
                            [],
                        ]
                    }
                },
            }
        },
        {'$addFields': {'total_matches': {'$add': ['$skill_matches', '$tool_matches']}}},
        {'$addFields': {'calculate_percentage': {'$cond': [{'$eq': [total_project_proficieny, 0]}, 0, {'$multiply': [{'$divide': ['$total_matches', total_project_proficieny]}, 100]}]}}},
        {'$addFields': {'match_percentage': {'$round': ['$calculate_percentage', 0]}}},
        # {'$match': {'match_percentage': {'$gt': 0}}},
        {
            '$addFields': {
                'user_id': '$talent_details.user_id',
                'email': '$user_details.email',
                'first_name': '$talent_details.first_name',
                'last_name': '$talent_details.last_name',
                'full_name': {'$concat': ['$talent_details.first_name', ' ', '$talent_details.last_name']},
                'image_uri': '$talent_details.image_uri',
                'projects_worked_on_count': '$talent_details.projects_worked_on_count',
                'rating': '$talent_details.rating',
                'role': '$talent_details.role',
            }
        },
        {'$sort': {'match_percentage': -1}},
    ]

    if search_text:
        team_members_query.append({'$match': {'full_name': {'$regex': search_text, '$options': 'i'}}})

    team_members_query.append(
        {
            '$project': {
                '_id': 0,
                'user_id': 1,
                'email': 1,
                'first_name': 1,
                'last_name': 1,
                'image_uri': 1,
                'projects_worked_on_count': 1,
                'rating': 1,
                'role': {'_id': 1, 'name': 1},
                'match_percentage': 1,
                'member_type': 1,
            }
        }
    )

    team_members = await core_service.query_read(Collections.TEAM_MEMBERS, aggregate=team_members_query, page=page, page_size=page_size, paging_data=True)

    return team_members


async def get_best_talents(team_id: str, search_text: Optional[str], page: int, page_size: int, token: dict[str, Any]) -> dict[str, Any]:
    """
    Retrieves the best talents based on the provided search criteria.

    Args:
        team_id (str): The ID of the team to retrieve talents for.
        search_text (Optional[str]): The text to search for in talent names.
        page (int): The page number of results to retrieve.
        page_size (int): The number of results per page.
        token (dict[str, Any]): The user's authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the best talents matching the search criteria.
    """
    user_id = token['user_id']
    await check_for_team_member(user_id, team_id)
    aggregate_query: list[dict[str, Any]] = await get_matching_aggregate_for_team(team_id)
    if search_text:
        aggregate_query.extend(get_search_aggregate_query(search_text))
    aggregate_query.extend(aggregate.get_restricted_user_aggregate_query())
    aggregate_query.append(get_projection_for_talent_suggestion())
    return await core_service.query_read(Collections.TALENT_INFO, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def get_favourite_talents(team_id: str, search_text: Optional[str], page: int, page_size: int, token: dict[str, Any]) -> dict[str, Any]:
    """
    Retrieves the favourite talents for a specific team.

    Args:
        team_id (str): The ID of the team.
        search_text (Optional[str]): The text to search for in the talents.
        page (int): The page number of the results.
        page_size (int): The number of results per page.
        token (dict[str, Any]): The user's authentication token.

    Returns:
        dict[str, Any]: The dictionary containing the favourite talents.
    """
    user_id = token['user_id']
    await check_for_team_member(user_id, team_id)
    aggregate_query: list[dict[str, Any]] = [
        {'$lookup': {'from': Collections.FAVOURITES, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'favourites'}},
        {'$unwind': {'path': '$favourites', 'preserveNullAndEmptyArrays': True}},
        {'$match': {'$and': [{'favourites': {'$exists': True}}, {'favourites.fav_by': team_id}, {'favourites.fav_type': 'TALENT'}]}},
    ]
    aggregate_query.extend(await get_matching_aggregate_for_team(team_id))
    if search_text:
        aggregate_query.extend(get_search_aggregate_query(search_text))
    aggregate_query.extend(aggregate.get_restricted_user_aggregate_query())
    aggregate_query.append(get_projection_for_talent_suggestion())
    return await core_service.query_read(Collections.TALENT_INFO, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def get_alma_mater_talents(team_id: str, search_text: Optional[str], page: int, page_size: int, token: dict[str, Any]) -> dict[str, Any]:
    """
    Retrieves a list of talents from the alma-mater associated with a specific team.

    Args:
        team_id (str): The ID of the team.
        search_text (Optional[str]): The text to search for in the talents.
        page (int): The page number to retrieve.
        page_size (int): The number of talents per page.
        token (dict[str,Any]): The user token.

    Returns:
        dict[str, Any]: A dictionary containing the talents retrieved from the alma-mater.
    """
    user_id = token['user_id']
    await check_for_team_member(user_id, team_id)
    aggregate_query: list[dict[str, Any]] = await get_matching_aggregate_for_team(team_id)
    aggregate_query.append({'$match': {'is_alma_mater': True}})
    if search_text:
        aggregate_query.extend(get_search_aggregate_query(search_text))
    aggregate_query.extend(aggregate.get_restricted_user_aggregate_query())
    aggregate_query.append(get_projection_for_talent_suggestion())
    return await core_service.query_read(Collections.TALENT_INFO, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def send_invitations(team_id: str, talent_ids: list[str], redirect_url: str, message: Optional[str], token: dict[str, Any]):
    """
    Sends invitations to a list of talents to join a team.

    Args:
        team_id (str): The ID of the team to send invitations to.
        talent_ids (list[str]): A list of talent IDs to send invitations to.
        redirect_url (str): The URL to redirect the talents to after accepting the invitation.
        message (Optional[str]): An optional message to include in the invitation.
        token (dict[str, Any]): A dictionary containing the user token.

    Returns:
        dict: A dictionary containing the message 'Invitation(s) sent!'.
    """
    message = str(message)
    if talent_ids:
        for talent_id in talent_ids:
            invite_request = {'user_id': talent_id, 'team_id': team_id, 'message': message}
            invite_request = team_models.TeamMemberInviteRequest(**invite_request)

            await invite_team_member(invite_request, token, redirect_url)

    return {'message': 'Invitation(s) sent!'}


async def get_invitation(invitation_id: str):
    """
    Retrieves an invitation by its ID.

    Args:
        invitation_id: The ID of the invitation to retrieve.

    Returns:
        The retrieved invitation record. If no record is found, an empty dictionary is returned.
    """
    custom_projection: dict[str, Any] = {
        '_id': 1,
        'invitation_message': 1,
        'invitation_by': {'user_id': 1, 'role': 1, 'first_name': 1, 'last_name': 1, 'image_uri': 1},
        'team_info': {'_id': 1, 'name': 1},
        'invitation_status': 1,
    }
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'_id': invitation_id}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'invitation_by.user_id', 'foreignField': 'user_id', 'as': 'invitation_by'}},
        {'$unwind': {'path': '$invitation_by', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'invitation_by.role', 'foreignField': '_id', 'as': 'invitation_by.role'}},
        {'$unwind': {'path': '$invitation_by.role', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TEAM_INFO, 'localField': 'invitation_for.team_id', 'foreignField': '_id', 'as': 'team_info'}},
        {'$unwind': {'path': '$team_info', 'preserveNullAndEmptyArrays': True}},
        {'$project': custom_projection},
    ]
    record = await core_service.query_read(Collections.INVITATIONS, aggregate=aggregate_query)
    return record[0] if len(record) else {}


async def check_for_team_member(user_id: str, team_id: str):
    """
    Check if a user is a member of a team.

    Args:
        user_id (str): The ID of the user to check.
        team_id (str): The ID of the team to check.

    Raises:
        HTTPException: If the user is not a member of the team.

    Returns:
        None
    """
    custom_exception = localization.EXCEPTION_TEAM_MEMBER_NOT_FOUND
    if not await core_service.read_one(Collections.TEAM_MEMBERS, {'user_id': user_id, 'team_id': team_id}):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=custom_exception)


async def get_matching_aggregate_for_team(team_id: str) -> list[dict[str, Any]]:
    """
    Retrieves the matching aggregate for a given team ID.

    Args:
        team_id (str): The ID of the team.

    Returns:
        list[dict[str, Any]]: A list of dictionaries representing the matching aggregate.
    """
    educational_institutes, team_member_ids = [], []
    all_members = await core_service.read_many(Collections.TEAM_MEMBERS, {'team_id': team_id, 'is_deleted': False})
    for member in all_members:
        team_member_ids.append(member['user_id'])
        talent_info = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': member['user_id']})
        education = talent_info.get('educational_institute', [])
        educational_institutes.extend(item.get('institution', '') for item in education)
    educational_institutes = await education_institutes.remove_other_education_institute(educational_institutes)
    (skills, tools) = await get_team_skills_and_tools(team_id)
    total_proficiency = len(skills) + len(tools)
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'user_id': {'$nin': team_member_ids}}},
        {'$lookup': {'from': Collections.USERS, 'foreignField': '_id', 'localField': 'user_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$match': {
                '$and': [{'is_deleted': False}, {'role': {'$exists': True, '$ne': ''}}, {'currency_preference': {'$exists': True, '$ne': ''}}, {'educational_institute': {'$exists': True, '$ne': []}}]
            }
        },
        {'$sort': {'created_at': -1}},
        {'$addFields': {'user_type': 'TALENT'}},
        {
            '$addFields': {
                'skill_matches': {'$size': {'$ifNull': [{'$filter': {'input': {'$ifNull': ['$expertise.skills', []]}, 'as': 'skill', 'cond': {'$in': ['$$skill', skills]}}}, []]}},
                'tool_matches': {'$size': {'$ifNull': [{'$filter': {'input': {'$ifNull': ['$expertise.tools', []]}, 'as': 'tool', 'cond': {'$in': ['$$tool', tools]}}}, []]}},
            }
        },
        {'$addFields': {'total_matches': {'$add': ['$skill_matches', '$tool_matches']}}},
        {'$addFields': {'calculate_percentage': {'$cond': [{'$eq': [total_proficiency, 0]}, 0, {'$multiply': [{'$divide': ['$total_matches', total_proficiency]}, 100]}]}}},
        {'$addFields': {'match_percentage': {'$round': ['$calculate_percentage', 0]}}},
        {'$addFields': {'is_alma_mater': {'$anyElementTrue': {'$map': {'input': educational_institutes, 'as': 'query', 'in': {'$in': ['$$query', '$educational_institute.institution']}}}}}},
        {'$sort': {'match_percentage': -1}},
    ]
    return aggregate_query


def get_search_aggregate_query(search_text: str) -> list[dict[str, Any]]:
    """
    Generate a search aggregate query based on the given search text.

    Args:
        search_text (str): The search text to be used for matching.

    Returns:
        list[dict[str, Any]]: The generated search aggregate query.
    """
    search_text = re.escape(search_text)

    aggregate_query: list[dict[str, Any]] = [{'$match': {'$or': [{'first_name': {'$regex': search_text, '$options': 'i'}}, {'last_name': {'$regex': search_text, '$options': 'i'}}]}}]

    return aggregate_query


async def get_team_skills_and_tools(team_id: str) -> tuple[list[str], list[str]]:
    """
    Async function that gets the skills and tools associated with a team.

    Args:
        team_id (str): The unique identifier of the team.

    Returns:
        tuple: A tuple containing two lists. The first list contains the team's skills, and the second list contains the team's tools.
    """
    team_info = await core_service.read_one(Collections.TEAM_INFO, {'_id': team_id, 'is_deleted': False})
    skills: list[str] = team_info['skills']
    tools: list[str] = team_info['tools']
    return (skills, tools)


def get_projection_for_talent_suggestion() -> dict[str, Any]:
    """
    Returns a projection query for talent suggestions.

    Args:
        None

    Returns:
        A dictionary containing the projection query.
    """
    return {'$project': constants.TALENT_SUGGESTION_FIELDS}


async def create_team_join_request(params: team_models.JoinRequest, token: dict[str, Any]) -> dict[str, str]:
    """
    Create a team join request.

    Args:
        params (TeamJoinRequest): The parameters for the team join request.
        token (dict[str, Any]): The token dictionary containing the user ID.

    Returns:
        dict[str, str]: A dictionary with the message indicating the success of the operation.
    """
    user_id = token['user_id']

    # ensure user is not already a member of the team
    team_member = await core_service.read_one(Collections.TEAM_MEMBERS, {'team_id': params.team_id, 'user_id': user_id})
    if team_member:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_ALREADY_A_TEAM_MEMBER)
    # ensure that there is no pending join request already
    pending_join_request = await core_service.read_one(Collections.TEAM_JOIN_REQUESTS, {'team_id': params.team_id, 'user_id': user_id, 'status': enums.TeamJoinRequestStatus.PENDING})
    if pending_join_request:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_REQUEST_ALREADY_EXISTS)
    # create a team request db instance
    params_dict = params.dict()
    params_dict['user_id'] = user_id
    team_request_db = team_models.JoinRequestDB(**params_dict)
    # save the instance to the database
    await core_service.create_one(Collections.TEAM_JOIN_REQUESTS, team_request_db)

    # send notifications to all the members of the team about the join request
    await create_notification_for_team_join_request(user_id, params.team_id)

    return {'message': 'Team join request created successfully'}


async def change_team_join_request_status(request_id: str, invitation_status: enums.TeamJoinRequestStatus, token: dict[str, Any]):
    user_id = token['user_id']
    join_request = await core_service.read_one(Collections.TEAM_JOIN_REQUESTS, {'_id': request_id})
    if not join_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_JOIN_REQUEST_NOT_FOUND)
    team_id = join_request['team_id']
    await check_for_team_member(user_id, team_id)
    if join_request['status'] != enums.TeamJoinRequestStatus.PENDING:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_STATUS_CHANGE_NOT_ALLOWED)

    join_request['status'] = invitation_status
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(Collections.TEAM_JOIN_REQUESTS, data_filter={'_id': request_id}, update=join_request, session=session)
            if invitation_status == enums.TeamJoinRequestStatus.ACCEPTED:
                new_team_member = team_models.TeamMemberDB(user_id=join_request['user_id'], team_id=team_id)
                await core_service.create_one(Collections.TEAM_MEMBERS, new_team_member, session=session)

    return {'message': f'Team join request {invitation_status} successfully'}


async def create_notification_for_team_join_request(user_id: str, team_id: str):
    """
    Create a notification for a team join request.

    Args:
        user_id (str): The ID of the user making the join request.
        team_id (str): The ID of the team for which the join request is being made.

    Returns:
        None
    """
    talent_details = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id, 'is_deleted': False})

    team_members: list[dict[str, Any]] = await core_service.read_many(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'is_deleted': False})

    notification_data = []

    for member in team_members:
        # Create the notification instances in the database.
        member_id: str = member.get('user_id')
        notification_info = {
            'topic': f'u{member_id}',
            'title': 'Team Join Request',
            'message': f'From: {talent_details.get("first_name")} {talent_details.get("last_name")}',
            'custom_payload': {'team_id': team_id, 'from_talent': user_id, 'to_talent': member_id, 'priority': enums.NotificationPriority.PRIORITY_2.value},
        }
        notification_info = NotificationDB(**notification_info).dict()
        notification_data.append(notification_info)
        asyncio.create_task(send_push_notification(title='Team Join Request', message=f'From : {talent_details.get("first_name")} {talent_details.get("last_name")}', topic=member_id))
    await core_service.create_many(Collections.NOTIFICATIONS, notification_data)


async def update_member_type(user_id: str, team_id: str, member_type: str):
    team_member_details = await check_team_member(team_id, user_id)
    team_info = await core_service.read_one(Collections.TEAM_INFO, {'_id': team_id})
    if not team_info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)
    if team_member_details['member_type'] == member_type:
        if member_type == enums.TeamMemberType.ADMIN.value:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_ALREADY_A_ADMIN)
        elif member_type == enums.TeamMemberType.MEMBER.value:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_ALREADY_A_TEAM_MEMBER)
    await core_service.update_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'user_id': user_id}, update={'$set': {'member_type': member_type}})
    title = 'Membership Updated'
    message = f'Your role has been updated to {member_type.capitalize()} for {team_info["team_type"].capitalize()}: {team_info["name"].capitalize()}'
    notification_info = {
        'topic': f'u{user_id}',
        'title': title,
        'message': message,
        'custom_payload': {'team_id': team_id, 'switch_team_id': team_id, 'priority': enums.NotificationPriority.PRIORITY_2.value, 'team_type': team_info['team_type']},
    }
    notification_info = NotificationDB(**notification_info).dict()
    asyncio.create_task(send_push_notification(title=title, message=message, topic=user_id))
    await core_service.create_one(Collections.NOTIFICATIONS, notification_info)
    return {'message': 'Your team member role has been updated successfully'}
