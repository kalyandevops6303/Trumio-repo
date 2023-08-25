import asyncio
from typing import Any

from bson.objectid import ObjectId
from fastapi import HTTPException, status

from app.server.database import core_data as core_service
from app.server.models.fcm import NotificationDB
from app.server.models.invitations import InvitationCreateDB, InvitationCreateRequest, InvitedBy, InvitedFor, Invitee
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils
from app.server.vendor.fcm import send as send_push_notification


async def invite(params: InvitationCreateRequest, token: dict[str, Any]) -> dict[str, Any]:

    user_id = token['user_id']
    user_type = token['user_type']
    message = str(params.message) if params.message else ''
    invitations: list[dict[str, Any]] = []
    notifications: list[dict[str, Any]] = []

    if user_type == enums.Role.CLIENT:
        (invited_by, invited_for) = await get_client_invited_by_invited_for(params, user_id)
    else:
        (invited_by, invited_for) = await get_talent_invited_by_invited_for(params, user_id)

    if params.to_entity.team_ids:
        invitations.extend(create_invitations_for_team(team_ids=params.to_entity.team_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=params.redirect_url))
        project_id = params.invited_for.project_id or ''
        notifications.extend(await handle_notifications_for_team_id(team_ids=params.to_entity.team_ids, project_id=project_id, client_id=user_id))
    if params.to_entity.user_ids:
        invitations.extend(create_invitations_for_talent(talent_ids=params.to_entity.user_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=params.redirect_url))
        notifications.extend(await get_notifications_for_talent(user_ids=params.to_entity.user_ids, invited_for=invited_for, client_id=user_id))
    if params.to_entity.email_ids:
        invitations.extend(create_invitations_for_talent(talent_ids=params.to_entity.email_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=params.redirect_url))

    await core_service.create_many(Collections.INVITATIONS, invitations)
    await core_service.create_many(Collections.NOTIFICATIONS, notifications)

    return {'message': 'Invitation sent successfully'}


async def get_notifications_for_talent(user_ids: list[str], invited_for: InvitedFor, client_id: str) -> list[NotificationDB]:
    notifications = []

    for user_id in user_ids:
        if invited_for.invitation_type == enums.InvitationType.PROJECT:
            project_id = str(invited_for.project_id) or ''
            project = await core_service.read_one(Collections.PROJECTS, {'_id': project_id})
            notification = get_notification_info_for_project_invite(user_id=user_id, project_id=project_id, project=project, client_id=client_id)
            notifications.append(NotificationDB(**notification))
            title = 'Project Invitation'
            message = f'Project name : {project["details"]["name"]}'
        elif invited_for.invitation_type == enums.InvitationType.TEAM:
            team_id = str(invited_for.team_id) or ''
            team = await core_service.read_one(Collections.TEAMS, {'_id': team_id})
            notification = get_notification_info_team_project_invite(user_id=user_id, invitation_type=invited_for.invitation_type, entity=team, from_team=team_id)
            notifications.append(NotificationDB(**notification))
            title = 'Team Invitation'
            message = f'Team name : {team["name"]}'
        else:
            project_id = str(invited_for.project_id) or ''
            team_id = str(invited_for.team_id) or ''
            project = await core_service.read_one(Collections.PROJECTS, {'_id': project_id})
            notification = get_notification_info_team_project_invite(user_id=user_id, invitation_type=invited_for.invitation_type, entity=project, from_team=team_id)
            notifications.append(NotificationDB(**notification))
            title = 'Project Team Invitation'
            message = f'Project name : {project["details"]["name"]}'
        asyncio.create_task(send_push_notification(title=title, message=message, topic=user_id))
    return notifications


async def handle_notifications_for_team_id(team_ids: list[str], project_id: str, client_id: str) -> list[NotificationDB]:
    notifications = []
    for team_id in team_ids:
        notifications.extend(await get_notifications_for_team(team_id=team_id, project_id=project_id, client_id=client_id))

    return notifications


async def get_notifications_for_team(team_id: str, project_id: str, client_id: str) -> list[NotificationDB]:
    team_members = await core_service.read_many(Collections.TEAM_MEMBERS, {'team_id': team_id})
    project = await core_service.read_one(Collections.PROJECTS, {'_id': project_id})
    notifications = []
    current_date_in_epochs = date_utils.get_today_midnight_time()
    for team_member in team_members:
        member_id = team_member['user_id']
        notification_info = get_notification_info_for_project_invite(user_id=member_id, project_id=project_id, project=project, client_id=client_id)
        notifications.append(NotificationDB(**notification_info))
        if current_date_in_epochs >= project['listing_details']['start_date_epoch']:
            asyncio.create_task(send_push_notification(title='Project Invitation', message=f'Project name : {project["details"]["name"]}', topic=member_id))
    return notifications


def get_notification_info_for_project_invite(user_id: str, project_id: str, project: dict[str, Any], client_id: str) -> dict[str, Any]:
    return {
        'priority': enums.NotificationPriority.PRIORITY_1.value,
        'topic': f'u{user_id}',
        'title': 'Project Invitation',
        'message': f'Project name : {project["details"]["name"]}',
        'custom_payload': {
            'project_id': project_id,
            'listing_start_date_epoch': project['listing_details']['start_date_epoch'],
            'listing_end_date_epoch': project['listing_details']['end_date_epoch'],
            'from_client': client_id,
            'to_talent': user_id,
        },
    }


def get_notification_info_team_project_invite(user_id: str, invitation_type: enums.InvitationType, entity: dict[str, Any], from_team: str) -> dict[str, Any]:

    notification_info = {'priority': enums.NotificationPriority.PRIORITY_1.value, 'topic': f'u{user_id}'}
    if invitation_type == enums.InvitationType.TEAM:
        notification_info['title'] = 'Team Invitation'
        notification_info['message'] = f'Team name : {entity["name"]}'
        notification_info['custom_payload'] = {'team_id': entity['team_id'], 'from_team': from_team}
    else:
        notification_info['title'] = 'Project Team Invitation'
        notification_info['message'] = f'Project name : {entity["name"]}'
        notification_info['custom_payload'] = {'project_id': entity['project_id'], 'from_team': from_team}

    return notification_info


async def get_client_invited_by_invited_for(params: InvitationCreateRequest, user_id: str) -> tuple[InvitedBy, InvitedFor]:
    if params.invitation_type != enums.InvitationType.PROJECT:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_INVITATION_TYPE_REQUIRED)
    invitation_by = InvitedBy(user_id=user_id, entity=enums.Entity.CLIENT)
    if not params.invited_for.project_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_PROJECT_ID_REQUIRED)
    await check_project_client(project_id=params.invited_for.project_id, client_id=user_id)
    invitation_for = InvitedFor(project_id=params.invited_for.project_id, invitation_type=params.invitation_type)
    return invitation_by, invitation_for


async def get_talent_invited_by_invited_for(params: InvitationCreateRequest, user_id: str) -> tuple[InvitedBy, InvitedFor]:
    if not params.from_entity or not params.from_entity.team_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_TEAM_ID_REQUIRED)
    await check_team_member(talent_id=user_id, team_id=params.from_entity.team_id)
    invitation_by = InvitedBy(team_id=params.from_entity.team_id, user_id=user_id, entity=enums.Entity.TEAM)
    if params.invitation_type == enums.InvitationType.TEAM:
        invitation_for = InvitedFor(team_id=params.from_entity.team_id, invitation_type=params.invitation_type)
    elif params.invited_for.project_id:
        invitation_for = InvitedFor(project_id=params.invited_for.project_id, team_id=params.from_entity.team_id, invitation_type=params.invitation_type)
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


def create_invitations_for_talent(talent_ids: list[str], invited_by: InvitedBy, invited_for: InvitedFor, message: str, redirect_url: str) -> list[dict[str, Any]]:
    invitations = []
    for talent_id in talent_ids:
        invitation_to = Invitee(user_id=talent_id, entity=enums.Entity.TALENT)
        invitation = create_invitation_object(invited_by, invitation_to, invited_for, message, redirect_url, True)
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
        '_id': str(ObjectId()),
        'invitation_for': invitation_for,
        'invitation_by': invitation_by,
        'invitation_to': invitation_to,
        'user_status': user_status,
        'invitation_message': message,
        'redirect_url': redirect_url,
    }
    invitation = InvitationCreateDB(**invitation)
    return invitation.dict()
