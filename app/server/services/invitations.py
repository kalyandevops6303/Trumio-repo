import asyncio
from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, status

from app.server.database import core_data as core_service
from app.server.models.invitations import InvitationCreateDB, InvitationCreateRequest, InvitedBy, InvitedFor, Invitee
from app.server.services.validations import check_talent, check_team
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, template_util, token_util
from app.server.vendor.email import send_email
from app.server.vendor.fcm import send as send_push_notification


async def invite(params: InvitationCreateRequest, token: dict[str, Any]) -> dict[str, Any]:

    invitations = []
    message = str(params.message) if params.message else ''
    redirect_url = str(params.redirect_url) if params.redirect_url else ''

    project = await core_service.read_one(Collections.PROJECTS, {'_id': params.invited_for.project_id}) if params.invited_for.project_id else {}
    team = await core_service.read_one(Collections.TEAM_INFO, {'_id': params.invited_for.team_id}) if params.invited_for.team_id else {}

    if params.invitation_type == enums.InvitationType.PROJECT:
        (invited_by, invited_for) = await get_client_invited_by_invited_for(params, token)
        sender_details = await core_service.read_one(Collections.CLIENT_INFO, {'user_id': token['user_id']})
    else:
        (invited_by, invited_for) = await get_talent_invited_by_invited_for(params, team, token)
        sender_details = await core_service.read_one(Collections.TALENT_INFO, {'user_id': token['user_id']})

    if params.to_entity.email_ids:
        create_notifications = False
        invitations.extend(
            create_invitations_for_talent(talent_ids=params.to_entity.email_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=redirect_url, registered=False)
        )
    else:
        create_notifications = True
        if params.to_entity.team_ids:
            invitations.extend(await create_invitations_for_team(team_ids=params.to_entity.team_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=redirect_url))
        if params.to_entity.user_ids:
            invitations.extend(create_invitations_for_talent(talent_ids=params.to_entity.user_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=redirect_url))
    invitation_ids: list[str] = (await core_service.create_many(collection_name=Collections.INVITATIONS, data=invitations)).get('ids')

    for invitation in invitations:
        invitation['_id'] = invitation_ids[invitations.index(invitation)]

    if create_notifications:
        await handle_overall_notifications(invitations, team, project, sender_details)
    else:
        email_ids: list[str] = params.to_entity.email_ids
        await handle_send_email_for_non_registered_users(email_ids, invitations, team, project, sender_details)

    return {'message': 'Invitation sent successfully'}


async def accept_invitation(invitation_id: str, team_id: Optional[str], token: dict[str, Any]):

    # Only a talent or a team member can accept an invitation.
    existing_talent = await check_talent(token['user_id'])

    if team_id:
        await check_team(team_id)
        await check_team_member(existing_talent['user_id'], team_id)

    existing_invitation = await core_service.read_one(Collections.INVITATIONS, {'_id': invitation_id, 'is_deleted': False})
    if not existing_invitation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INVITE_NOT_FOUND)

    # To accept the invite, the invitation should always be in PENDING status.
    if existing_invitation['invitation_status'] != enums.InvitationStatus.PENDING.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid invitation status!')

    # Validate if the invitation is accessed by the entity it was sent to in the first place.
    if existing_invitation['invitation_to']['entity'] == enums.ProfileType.TALENT.value:
        if existing_talent['user_id'] != existing_invitation['invitation_to']['user_id']:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid access to invitation!')
    elif existing_invitation['invitation_to']['entity'] == enums.ProfileType.TEAM.value:
        if existing_talent['user_id'] != existing_invitation['invitation_to']['user_id'] or team_id != existing_invitation['invitation_to']['team_id']:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid access to invitation!')

    # Change the invitation status to ACCEPTED.
    await core_service.update_one(
        Collections.INVITATIONS,
        data_filter={'_id': existing_invitation['_id']},
        update={'$set': {'invitation_status': enums.InvitationStatus.ACCEPTED.value, 'user_status': enums.UserStatus.REGISTERED.value, 'has_visited': True}},
    )

    # The team membership will be created in both scenarios when the talent is accepting the TEAM invitation
    # or the PROJECT_TEAM invitation.
    await add_team_member(existing_invitation['invitation_to']['user_id'], existing_invitation['invitation_for']['team_id'])

    # Project team invitation.
    existing_bid = None
    if existing_invitation['invitation_for']['invitation_type'] == enums.InvitationType.PROJECT_TEAM.value:
        updated_workers = []
        existing_bid = await core_service.read_one(Collections.BIDS, {'project_id': existing_invitation['invitation_for']['project_id'], 'bid_by.entity_id': team_id, 'is_deleted': False})
        if not existing_bid:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_BID_NOT_FOUND)

        for worker in existing_bid['workers']:
            if worker['role'] == existing_invitation['invitation_for']['role']:
                worker['user_id'] = existing_talent['user_id']
                worker['first_name'] = existing_talent['first_name']
                worker['last_name'] = existing_talent['last_name']
                worker['accepted_date'] = date_utils.get_today_midnight_time()
                # @todo More information is needed in the invitation for SIMPLE / ADVANCED bid.

            updated_workers.append(worker)

        # Update the bid with the new worker.
        existing_bid = await core_service.update_one(Collections.BIDS, data_filter={'_id': existing_bid['_id']}, update={'$set': {'workers': updated_workers}})

        # @todo The contract should also be sent to the worker if the contract is initiated by the client.

    return existing_invitation


async def get_invitation_by_id(invitation_id: str) -> dict[str, Any]:
    custom_projection: dict[str, Any] = {
        '_id': 1,
        'invitation_message': 1,
        'invitation_by': {'user_id': 1, 'role': 1, 'first_name': 1, 'last_name': 1, 'image_uri': 1},
        'team_info': {'_id': 1, 'name': 1},
        'invitation_status': 1,
        'project_info': 1,
    }
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'_id': invitation_id}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'invitation_by.user_id', 'foreignField': 'user_id', 'as': 'talent_info'}},
        {'$unwind': {'path': '$talent_info', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'invitation_by.user_id', 'foreignField': 'user_id', 'as': 'client_info'}},
        {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'invitation_by': {'$ifNull': ['$talent_info', '$client_info']}}},
        {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'invitation_by.role', 'foreignField': '_id', 'as': 'invitation_by.role'}},
        {'$unwind': {'path': '$invitation_by.role', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TEAM_INFO, 'localField': 'invitation_for.team_id', 'foreignField': '_id', 'as': 'team_info'}},
        {'$unwind': {'path': '$team_info', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.PROJECTS, 'localField': 'invitation_for.project_id', 'foreignField': '_id', 'as': 'project_info'}},
        {'$unwind': {'path': '$project_info', 'preserveNullAndEmptyArrays': True}},
        {'$project': custom_projection},
    ]
    record = await core_service.query_read(Collections.INVITATIONS, aggregate=aggregate_query)
    return record[0] if len(record) else {}


async def get_invitations(project_id: str, team_id: str, page: int, page_size: int, token: dict[str, Any]) -> list[dict[str, Any]]:
    custom_projection: dict[str, Any] = {
        '_id': 1,
        'invitation_message': 1,
        'invitation_by': {'user_id': 1, 'role': 1, 'first_name': 1, 'last_name': 1, 'image_uri': 1},
        'team_info': {'_id': 1, 'name': 1},
        'invitation_status': 1,
        'project_info': 1,
    }
    if project_id and team_id:
        project_type_match: dict[str, Any] = {'invitation_for.invitation_type': enums.InvitationType.PROJECT_TEAM}
    elif team_id:
        project_type_match = {'invitation_for.invitation_type': enums.InvitationType.TEAM}
    else:
        project_type_match = {'invitation_for.invitation_type': enums.InvitationType.PROJECT}
    from_entity_match: dict[str, Any] = {'invitation_by.user_id': token['user_id']}
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'$and': [project_type_match, from_entity_match]}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'invitation_by.user_id', 'foreignField': 'user_id', 'as': 'talent_info'}},
        {'$unwind': {'path': '$talent_info', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'invitation_by.user_id', 'foreignField': 'user_id', 'as': 'client_info'}},
        {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'invitation_by': {'$ifNull': ['$talent_info', '$client_info']}}},
        {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'invitation_by.role', 'foreignField': '_id', 'as': 'invitation_by.role'}},
        {'$unwind': {'path': '$invitation_by.role', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TEAM_INFO, 'localField': 'invitation_for.team_id', 'foreignField': '_id', 'as': 'team_info'}},
        {'$unwind': {'path': '$team_info', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.PROJECTS, 'localField': 'invitation_for.project_id', 'foreignField': '_id', 'as': 'project_info'}},
        {'$unwind': {'path': '$project_info', 'preserveNullAndEmptyArrays': True}},
        {'$project': custom_projection},
    ]
    return await core_service.query_read(Collections.INVITATIONS, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def handle_overall_notifications(invitations: list[dict[str, Any]], team: dict[str, Any], project: dict[str, Any], sender_details: dict[str, Any]) -> None:
    notifications = []
    for invitation in invitations:
        if invitation['invitation_to']['entity'] == enums.Entity.TEAM:
            notifications.extend(await create_notification_for_team(team_id=invitation['invitation_to']['team_id'], invitation=invitation, project=project, team=team, sender_details=sender_details))
        else:
            notifications.append(await create_notification_for_talent(user_id=invitation['invitation_to']['user_id'], invitation=invitation, project=project, team=team, sender_details=sender_details))
    await core_service.create_many(Collections.NOTIFICATIONS, notifications)


async def handle_send_email_for_non_registered_users(email_ids: list[str], invitations: list[dict[str, Any]], team: dict[str, Any], project: dict[str, Any], sender_details: dict[str, Any]) -> None:
    for invitation in invitations:
        email = email_ids[invitations.index(invitation)]
        if invitation['invitation_for']['invitation_type'] == enums.InvitationType.PROJECT:
            await send_email_for_project(user_id=invitation['invitation_to']['user_id'], email=email, invitation=invitation, project=project, sender_details=sender_details, push_notification=False)
        elif invitation['invitation_for']['invitation_type'] == enums.InvitationType.PROJECT_TEAM:
            link_response = await generate_deep_link(invitation['redirect_url'], invitation, project_id=project['_id'])
            await send_email_for_team_invite(
                user_id=invitation['invitation_to']['user_id'], email=email, invitation=invitation, team=team, sender_details=sender_details, link_response=link_response, push_notification=False
            )
        elif invitation['invitation_for']['invitation_type'] == enums.InvitationType.TEAM:
            link_response = await generate_deep_link(invitation['redirect_url'], invitation, team_id=team['_id'])
            await send_email_for_team_invite(
                user_id=invitation['invitation_to']['user_id'], email=email, invitation=invitation, team=team, sender_details=sender_details, link_response=link_response, push_notification=False
            )


async def create_notification_for_team(team_id: str, invitation: dict[str, Any], project: dict[str, Any], team: dict[str, Any], sender_details: dict[str, Any]) -> list[dict[str, Any]]:
    team_members = await core_service.read_many(Collections.TEAM_MEMBERS, {'team_id': team_id})
    team_member_ids = [team_member['user_id'] for team_member in team_members]
    team_members_notification = []
    for user_id in team_member_ids:
        team_members_notification.append(await create_notification_for_talent(user_id=user_id, invitation=invitation, project=project, team=team, sender_details=sender_details))

    return team_members_notification


async def create_notification_for_talent(user_id: str, invitation: dict[str, Any], project: dict[str, Any], team: dict[str, Any], sender_details: dict[str, Any]) -> dict[str, Any]:
    invitation_type = invitation['invitation_for']['invitation_type']
    user_details = await core_service.read_one(Collections.USERS, {'_id': user_id})
    email = user_details.get('email', '')
    if invitation_type == enums.InvitationType.PROJECT_TEAM:
        link_response = await generate_deep_link(redirect_url=invitation['redirect_url'], variables_dict=invitation, project_id=project['_id'])
        notification = get_notification_info_team_project_invite(user_id, project, team, invitation['_id'], link_response['token'])
        # @audit TODO use different email template for this
        await send_email_for_team_invite(user_id, email, invitation, team, sender_details, link_response)
    elif invitation_type == enums.InvitationType.PROJECT:
        await send_email_for_project(user_id, email, invitation, project, sender_details)
        notification = get_notification_info_for_project_invite(user_id=user_id, project=project, invitation_id=invitation['_id'])
    else:
        link_response = await generate_deep_link(redirect_url=invitation['redirect_url'], variables_dict=invitation, team_id=team['_id'])
        await send_email_for_team_invite(user_id, email, invitation, team, sender_details, link_response)
        notification = get_notification_info_for_team_invite(user_id, team, invitation['_id'], link_response['token'])
    return notification


async def send_email_for_team_invite(
    user_id: str, email: str, invitation: dict[str, Any], team: dict[str, Any], sender_details: dict[str, Any], link_response: dict[str, Any], push_notification: bool = True
):
    # pylint: disable=too-many-arguments
    invitation_by = sender_details['first_name'] + ' ' + sender_details['last_name']
    team_name = team['name']
    template_body = await template_util.get_template(
        'app/server/templates/invite_team_member.html', message=invitation['invitation_message'], invitation_by=invitation_by, team=team_name, invite_link=link_response['deep_link']
    )
    asyncio.create_task(send_email(recipients=[email], subject='Trumio Team Invitation', body=template_body, is_html=True))
    if push_notification:
        asyncio.create_task(send_push_notification(title='Team Invite', message=f'Invited to join the team : {team_name}', topic=f'{user_id}'))


async def send_email_for_project(user_id: str, email: str, invitation: dict[str, Any], project: dict[str, Any], sender_details: dict[str, Any], push_notification: bool = True) -> None:
    # pylint: disable=too-many-arguments
    current_date_in_epochs = date_utils.get_today_midnight_time()
    template_body = await template_util.get_template(
        'app/server/templates/project_invitation.html',
        message=invitation['invitation_message'],
        project_name=project['details']['name'],
        project_duration=project['details']['expected_duration']['duration'],
        project_duration_type=project['details']['expected_duration']['duration_type'],
        project_listing_start_date=project['listing_details']['start_date'],
        project_listing_end_date=project['listing_details']['end_date'],
        client_first_name=sender_details['first_name'],
        client_last_name=sender_details['last_name'],
        client_company_name=sender_details['company_name'],
    )
    if push_notification and current_date_in_epochs >= project['listing_details']['start_date_epoch']:
        asyncio.create_task(send_push_notification(title='Project Invitation', message=f'Project name : {project["details"]["name"]}', topic=user_id))
    asyncio.create_task(send_email(recipients=[email], subject='Trumio Project Invitation', body=template_body, is_html=True))


async def generate_deep_link(redirect_url: Optional[str], variables_dict: dict[str, Any], project_id: str = '', team_id: str = '') -> dict[str, Any]:
    """
    Generates a deep link using the given redirect URL and variables dictionary.

    Args:
        redirect_url (str): The URL to redirect to.
        variables_dict (dict): A dictionary containing variables to include in the deep link.

    Returns:
        tuple: A tuple containing the generated deep link and the expiration timestamp.
    """
    jwt_token, expires_at = token_util.create_jwt_token(payload=variables_dict, expires_delta=timedelta(hours=1))
    deep_link = f'{redirect_url}?data={jwt_token}&invite_id={variables_dict["_id"]}'
    if project_id:
        deep_link = f'{deep_link}&project_id={project_id}'
    if team_id:
        deep_link = f'{deep_link}&team_id={team_id}'
    return {'deep_link': deep_link, 'expires_at': expires_at, 'token': jwt_token}


def get_notification_info_for_project_invite(user_id: str, project: dict[str, Any], invitation_id: str) -> dict[str, Any]:
    return {
        'priority': enums.NotificationPriority.PRIORITY_1.value,
        'topic': f'u{user_id}',
        'notification_type': enums.NotificationType.PROJECT_INVITATION,
        'title': 'Project Invitation',
        'message': f'Project name : {project["details"]["name"]}',
        'status': enums.NotificationStatus.UNREAD.value,
        'custom_payload': {
            'project_id': project['_id'],
            'listing_start_date_epoch': project['listing_details']['start_date_epoch'],
            'listing_end_date_epoch': project['listing_details']['end_date_epoch'],
            'from_client': project['client_user_id'],
            'to_talent': user_id,
            'invitation_id': invitation_id,
        },
    }


def get_notification_info_for_team_invite(user_id: str, team: dict[str, Any], invitation_id: str, token: str) -> dict[str, Any]:

    return {
        'priority': enums.NotificationPriority.PRIORITY_1.value,
        'topic': f'u{user_id}',
        'notification_type': enums.NotificationType.TEAM_INVITATION,
        'title': 'Team Invitation',
        'message': f'Team name : {team["name"]}',
        'status': enums.NotificationStatus.UNREAD.value,
        'custom_payload': {'team_id': team['_id'], 'from_team': team['_id'], 'invitation_id': invitation_id, 'token': token},
    }


def get_notification_info_team_project_invite(user_id: str, project: dict[str, Any], team: dict[str, Any], invitation_id: str, token: str) -> dict[str, Any]:

    return {
        'priority': enums.NotificationPriority.PRIORITY_1.value,
        'topic': f'u{user_id}',
        'notification_type': enums.NotificationType.PROJECT_INVITATION,
        'title': 'Project Team Invitation',
        'status': enums.NotificationStatus.UNREAD.value,
        'message': f'Project name : {project["details"]["name"]}',
        'custom_payload': {'project_id': project['_id'], 'from_team': team['_id'], 'invitation_id': invitation_id, 'token': token},
    }


async def get_client_invited_by_invited_for(params: InvitationCreateRequest, token: dict[str, Any]) -> tuple[InvitedBy, InvitedFor]:
    user_id = token['user_id']
    user_type = token['user_type']
    if user_type != enums.Role.CLIENT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_FORBIDDEN_ACCESS)
    if params.invitation_type != enums.InvitationType.PROJECT:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_INVITATION_TYPE_REQUIRED)
    invitation_by = InvitedBy(user_id=user_id, entity=enums.Entity.CLIENT)
    if not params.invited_for.project_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_PROJECT_ID_REQUIRED)
    await check_project_client(project_id=params.invited_for.project_id, client_id=user_id)
    invitation_for = InvitedFor(project_id=params.invited_for.project_id, invitation_type=params.invitation_type)
    return invitation_by, invitation_for


async def get_talent_invited_by_invited_for(params: InvitationCreateRequest, team: dict[str, Any], token: dict[str, Any]) -> tuple[InvitedBy, InvitedFor]:
    user_type = token['user_type']
    user_id = token['user_id']
    if user_type != enums.Role.TALENT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_FORBIDDEN_ACCESS)
    if not params.from_entity or not params.from_entity.team_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_TEAM_ID_REQUIRED)
    await check_team_member(talent_id=user_id, team_id=params.from_entity.team_id)
    invitation_by = InvitedBy(team_id=team['_id'], user_id=user_id, entity=enums.Entity.TEAM)
    if params.invitation_type == enums.InvitationType.TEAM:
        invitation_for = InvitedFor(team_id=team['_id'], invitation_type=params.invitation_type)
    elif params.invited_for.project_id:
        invitation_for = InvitedFor(project_id=params.invited_for.project_id, team_id=team['_id'], invitation_type=params.invitation_type)
    else:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_PROJECT_ID_REQUIRED)
    return invitation_by, invitation_for


async def check_project_client(project_id: str, client_id: str):
    project = await core_service.read_one(Collections.PROJECTS, {'_id': project_id, 'client_user_id': client_id})
    if not project:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_NOT_PROJECT_OWNER)


async def check_team_member(talent_id: str, team_id: str):
    team_member = await core_service.read_one(Collections.TEAM_MEMBERS, {'user_id': talent_id, 'team_id': team_id})
    if not team_member:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_TEAM_MEMBER_NOT_FOUND)


def create_invitations_for_talent(talent_ids: list[str], invited_by: InvitedBy, invited_for: InvitedFor, message: str, redirect_url: str, registered: bool = True) -> list[dict[str, Any]]:
    # pylint: disable=too-many-arguments
    invitations = []
    for talent_id in talent_ids:
        invitation_to = Invitee(user_id=talent_id, entity=enums.Entity.TALENT)
        invitation = create_invitation_object(invited_by, invitation_to, invited_for, message, redirect_url, registered)
        invitations.append(invitation)
    return invitations


def create_invitations_for_team(team_ids: list[str], invited_by: InvitedBy, invited_for: InvitedFor, message: str, redirect_url: str) -> list[dict[str, Any]]:
    invitations = []
    for team_id in team_ids:
        invitation_to = Invitee(team_id=team_id, entity=enums.Entity.TEAM)
        invitation = create_invitation_object(invited_by, invitation_to, invited_for, message, redirect_url, True)
        invitations.append(invitation)
    return invitations


def create_invitation_object(invitation_by: InvitedBy, invitation_to: Invitee, invitation_for: InvitedFor, message: str, redirect_url: str, is_registered: bool) -> dict[str, Any]:
    # pylint: disable=too-many-arguments
    user_status = enums.UserStatus.REGISTERED if is_registered else enums.UserStatus.UNREGISTERED
    invitation = {
        'invitation_for': invitation_for.dict(),
        'invitation_by': invitation_by.dict(),
        'invitation_status': enums.InvitationStatus.PENDING,
        'invitation_to': invitation_to.dict(),
        'user_status': user_status,
        'invitation_message': message,
        'redirect_url': redirect_url,
        'has_visited': False,
    }
    invitation = InvitationCreateDB(**invitation)
    return invitation.dict()


async def add_team_member(user_id: str, team_id: str):
    """
    Add a team member to the specified team.

    Parameters:
        user_id: The ID of the user to be added as a team member.
        team_id: The ID of the team to which the user will be added.
    """
    # create team member
    team_member = {'user_id': user_id, 'team_id': team_id}

    await core_service.create_one(Collections.TEAM_MEMBERS, data=team_member)
