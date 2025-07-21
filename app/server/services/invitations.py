# mypy: ignore-errors
# pylint: skip-file

import asyncio
import csv
import io
from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, UploadFile, status

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.models.invitations import (
    CreateRequest,
    CreateRequestDB,
    DelegateInvitationDB,
    DelegateInvitationRequest,
    FlexternInvitationDB,
    FlexternInvitationRequest,
    FlexternProjectInvitationDB,
    InvitationCreateDB,
    InvitationCreateRequest,
    InvitedBy,
    InvitedByFlexternInvitation,
    InvitedFor,
    Invitee,
    ProjectFlexternInvitationRequest,
    ProjectTeamAllocationRequest,
    RequestFor,
    RequestFrom,
    RequestTo,
    Workers,
)
from app.server.services.auth_manager import create_user
from app.server.services.validations import check_admin, check_client, check_delegate, check_flextern_project, check_project, check_talent, check_team, check_team_member, check_user, resolve_user
from app.server.static import constants, enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, token_util
from app.server.vendor import servicebus, storage
from app.server.vendor.fcm import send as send_push_notification
from app.server.vendor.notification.master import Notification


async def send_request(params: CreateRequest, team_id: Optional[str], token: dict[str, Any]):

    if len(params.requests_to.user_ids) > 25 or len(params.requests_to.team_ids) > 5 or len(params.requests_to.email_ids) > 25:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Max limit of requests is 25 for talents and 5 for teams!')

    all_requests = []
    message = 'Request(s) sent successfully!'
    existing_user = await resolve_user(token)

    if token['user_type'] == enums.Role.CLIENT.value and team_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot set team ID!')

    # If the talent is accessing the API.
    if team_id:
        existing_team = await check_team(team_id)
        await check_team_member(existing_user['user_id'], team_id)

    # If its only the project id, then it is a project invitation
    # from the client to all the talents / teams.
    if params.request_for.project_id and not params.request_for.team_id:

        existing_project = await check_project(params.request_for.project_id)
        existing_client = await check_client(existing_user['user_id'])
        request_from = RequestFrom(user_id=existing_user['user_id'], entity=enums.Entity.CLIENT.value, org_slug_id=existing_client.get('org_slug_id'))

        if existing_project['client_user_id'] != existing_user['user_id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Invalid client access for this project!')

        if params.requests_to.user_ids:
            all_requests.extend(await create_requests_for_user_ids(params, request_from, enums.RequestStatus.READ_ONLY))

        if params.requests_to.team_ids:
            all_requests.extend(await create_requests_for_team_ids(params, request_from, enums.RequestStatus.READ_ONLY))

        if params.requests_to.email_ids:
            all_requests.extend(await create_requests_for_email_ids(params, request_from, enums.RequestStatus.READ_ONLY))

    # If its not the team id with the a talent entity, then it is a team join request
    # from the talent to the team.
    elif not params.request_for.team_id and not params.request_for.project_id and not team_id:

        if token['user_type'] == enums.Role.CLIENT.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot send join requests!')

        # The talent shouldn't be able to send any requests to individual users on / off the platform.
        if params.requests_to.user_ids or params.requests_to.email_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Cannot send requests to individuals!')

        request_from = RequestFrom(user_id=existing_user['user_id'], entity=enums.Entity.TALENT.value)

        if params.requests_to.team_ids:
            all_requests.extend(await create_requests_for_team_ids(params, request_from, enums.RequestStatus.PENDING))

    # If its only the team id, then it is a team invitation
    # from the team to all the talents.
    elif params.request_for.team_id and not params.request_for.project_id and team_id:

        if token['user_type'] == enums.Role.CLIENT.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot send team invitations!')

        # The talent shouldn't be able to send any requests to individual users on / off the platform.
        if params.request_for.project_id or params.request_for.role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Team cannot send requests to for projects or roles!')

        existing_team = await check_team(params.request_for.team_id)
        await check_team_member(existing_user['user_id'], existing_team['_id'])
        request_from = RequestFrom(user_id=existing_user['user_id'], team_id=existing_team['_id'], entity=enums.Entity.TEAM.value)

        if params.requests_to.user_ids:
            all_requests.extend(await create_requests_for_user_ids(params, request_from, enums.RequestStatus.PENDING))

        if params.requests_to.email_ids:
            all_requests.extend(await create_requests_for_email_ids(params, request_from, enums.RequestStatus.PENDING))

    # If its the team id and the project id along with the role, then it is a project team invitation
    # from the team to all the talents.
    elif params.request_for.team_id and params.request_for.project_id and team_id:

        if token['user_type'] == enums.Role.CLIENT.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot send project team invitations!')

        if params.requests_to.team_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Teams cannot be invited for project teams!')

        if not params.request_for.team_id or not params.request_for.project_id or not params.request_for.role:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Project team invitation requires team id, project id and role!')

        existing_team = await check_team(params.request_for.team_id)
        await check_team_member(existing_user['user_id'], existing_team['_id'])
        request_from = RequestFrom(user_id=existing_user['user_id'], team_id=existing_team['_id'], entity=enums.Entity.TEAM.value)

        if params.requests_to.user_ids:
            all_requests.extend(await create_requests_for_user_ids(params, request_from, enums.RequestStatus.PENDING))

        if params.requests_to.email_ids:
            all_requests.extend(await create_requests_for_email_ids(params, request_from, enums.RequestStatus.PENDING))

    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid request!')

    # Create all the requests in the database.
    if all_requests:
        await core_service.create_many(Collections.REQUESTS, all_requests)
    else:
        message = 'No requests sent!'

    # invitations = []
    # message = str(params.message) if params.message else ''
    # redirect_url = str(params.redirect_url) if params.redirect_url else ''

    # project = await core_service.read_one(Collections.PROJECTS, {'_id': params.invited_for.project_id}) if params.invited_for.project_id else {}
    # team = await core_service.read_one(Collections.TEAM_INFO, {'_id': params.invited_for.team_id}) if params.invited_for.team_id else {}

    # if params.invitation_type == enums.InvitationType.PROJECT:
    #     (invited_by, invited_for) = await get_client_invited_by_invited_for(params, token)
    #     sender_details = await core_service.read_one(Collections.CLIENT_INFO, {'user_id': token['user_id']})
    # else:
    #     (invited_by, invited_for) = await get_talent_invited_by_invited_for(params, team, token)
    #     sender_details = await core_service.read_one(Collections.TALENT_INFO, {'user_id': token['user_id']})

    # if params.to_entity.email_ids:
    #     create_notifications = False
    #     invitations.extend(
    #         create_invitations_for_talent(talent_ids=params.to_entity.email_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=redirect_url, registered=False)
    #     )
    # else:
    #     create_notifications = True
    #     if params.to_entity.team_ids:
    #         invitations.extend(await create_invitations_for_team(team_ids=params.to_entity.team_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=redirect_url))
    #     if params.to_entity.user_ids:
    #         invitations.extend(create_invitations_for_talent(talent_ids=params.to_entity.user_ids, invited_by=invited_by, invited_for=invited_for, message=message, redirect_url=redirect_url))
    # invitation_ids: list[str] = (await core_service.create_many(collection_name=Collections.INVITATIONS, data=invitations)).get('ids')

    # for invitation in invitations:
    #     invitation['_id'] = invitation_ids[invitations.index(invitation)]

    # if create_notifications:
    #     await handle_overall_notifications(invitations, team, project, sender_details)
    # else:
    #     email_ids: list[str] = params.to_entity.email_ids
    #     await handle_send_email_for_non_registered_users(email_ids, invitations, team, project, sender_details)

    return message


async def create_requests_for_user_ids(params: CreateRequest, request_from: RequestFrom, request_status: enums.RequestStatus):

    requests = []

    for user_id in params.requests_to.user_ids:
        request_payload = CreateRequestDB(
            message=params.message,
            request_from=request_from.model_dump(),
            request_to=RequestTo(user_id=user_id).model_dump(),
            request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id, role=params.request_for.role).model_dump(),
            request_status=request_status,
        ).model_dump()
        requests.append(request_payload)

    return requests


async def create_requests_for_team_ids(params: CreateRequest, request_from: RequestFrom, request_status: enums.RequestStatus):

    requests = []

    for team_id in params.requests_to.team_ids:
        is_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'user_id': request_from.user_id, 'is_deleted': False})
        if not is_team_member:
            existing_team_members = await core_service.read_many(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'is_deleted': False})
            requests_payload = [
                CreateRequestDB(
                    message=params.message,
                    request_from=request_from.model_dump(),
                    request_to=RequestTo(user_id=existing_team_member['user_id'], team_id=existing_team_member['team_id']).model_dump(),
                    request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id).model_dump(),
                    request_type=enums.RequestType.JOIN.value if request_from.entity == enums.Entity.TALENT.value else enums.RequestType.INVITATION.value,
                    request_status=request_status,
                ).model_dump()
                for existing_team_member in existing_team_members
            ]
            requests.extend(requests_payload)

    return requests


async def create_requests_for_email_ids(params: CreateRequest, request_from: RequestFrom, request_status: enums.RequestStatus):

    requests = []

    for email_id in params.requests_to.email_ids:
        request_payload = CreateRequestDB(
            message=params.message,
            request_from=request_from.model_dump(),
            request_to=RequestTo(email_id=email_id).model_dump(),
            request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id, role=params.request_for.role).model_dump(),
            user_status=enums.UserStatus.UNREGISTERED.value,
            request_status=request_status,
        ).model_dump()
        registered_user = await core_service.read_one(Collections.USERS, data_filter={'email': email_id, 'checkpoint': enums.Checkpoint.COMPLETE.value, 'is_deleted': False})
        if registered_user:
            request_payload['request_to']['user_id'] = registered_user['_id']
            request_payload['user_status'] = enums.UserStatus.REGISTERED.value
        requests.append(request_payload)

    return requests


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
                if not worker['user_id']:
                    worker['user_id'] = existing_talent['user_id']
                    worker['first_name'] = existing_talent['first_name']
                    worker['last_name'] = existing_talent['last_name']
                    worker['accepted_date'] = date_utils.get_today_midnight_time()
                else:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invitation has already been accepted!')

            updated_workers.append(worker)

        # Update the bid with the new worker.
        existing_bid = await core_service.update_one(Collections.BIDS, data_filter={'_id': existing_bid['_id']}, update={'$set': {'workers': updated_workers}})

        # @todo The contract notification should also be sent to the worker if the contract is initiated by the client.
        existing_document = await core_service.read_one(
            Collections.PROJECT_DOCUMENTS,
            data_filter={'project_id': existing_invitation['invitation_for']['project_id'], 'bid_id': existing_bid['_id'], 'status': enums.DocumentStatus.ACTIVE.value, 'is_deleted': False},
        )
        if existing_document:
            for worker in existing_document['signatures']:
                if worker['role'] == existing_invitation['invitation_for']['role']:
                    worker['user_id'] = existing_talent['user_id']
                    worker['first_name'] = existing_talent['first_name']
                    worker['last_name'] = existing_talent['last_name']

    return 'You have accepted the invitation!'


async def reject_invitation(invitation_id: str, team_id: Optional[str], token: dict[str, Any]):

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

    # Change the invitation status to REJECTED.
    await core_service.update_one(
        Collections.INVITATIONS,
        data_filter={'_id': existing_invitation['_id']},
        update={'$set': {'invitation_status': enums.InvitationStatus.DECLINED.value, 'user_status': enums.UserStatus.REGISTERED.value, 'has_visited': True}},
    )

    return 'You have rejected the invitation!'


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
    # template_body = await template_util.get_template(
    #     'app/server/templates/invite_team_member.html', message=invitation['invitation_message'], invitation_by=invitation_by, team=team_name, invite_link=link_response['deep_link']
    # )
    notification_data = {'notification_type': 'TEAM_INVITATION_REQUEST', 'to_entity_emails': [email], 'metadata': {'user_name': invitation_by, 'team_name': team_name}}

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)

    # notification = Notification(notification_type='TEAM_INVITATION_REQUEST', to_entity_emails=[email], metadata={'user_name': invitation_by, 'team_name': team_name})
    # asyncio.create_task(notification.send_notifications())
    if push_notification:
        asyncio.create_task(send_push_notification(title='Team Invite', message=f'Invited to join the team : {team_name}', topic=f'{user_id}'))


async def send_email_for_project(user_id: str, email: str, invitation: dict[str, Any], project: dict[str, Any], sender_details: dict[str, Any], push_notification: bool = True) -> None:
    # pylint: disable=too-many-arguments
    current_date_in_epochs = date_utils.get_today_midnight_time()
    # template_body = await template_util.get_template(
    #     'app/server/templates/project_invitation.html',
    #     message=invitation['invitation_message'],
    #     project_name=project['details']['name'],
    #     project_duration=project['details']['expected_duration']['duration'],
    #     project_duration_type=project['details']['expected_duration']['duration_type'],
    #     project_listing_start_date=project['listing_details']['start_date'],
    #     project_listing_end_date=project['listing_details']['end_date'],
    #     client_first_name=sender_details['first_name'],
    #     client_last_name=sender_details['last_name'],
    #     client_company_name=sender_details['company_name'],
    # )
    if push_notification and current_date_in_epochs >= project['listing_details']['start_date_epoch']:
        asyncio.create_task(send_push_notification(title='Project Invitation', message=f'Project name : {project["details"]["name"]}', topic=user_id))

    notification = Notification(
        notification_type='PROJECT_INVITATION_REQUEST',
        to_entity_emails=[email],
        metadata={'project_name': project['details']['name'], 'client_name': sender_details['first_name'] + ' ' + sender_details['last_name']},
    )
    # asyncio.create_task(send_email(recipients=[email], subject='Trumio Project Invitation', body=template_body, is_html=True))
    asyncio.create_task(notification.send_notifications())


async def generate_deep_link(redirect_url: Optional[str], variables_dict: dict[str, Any], project_id: str = '', team_id: str = '') -> dict[str, Any]:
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
        'invitation_for': invitation_for.model_dump(),
        'invitation_by': invitation_by.model_dump(),
        'invitation_status': enums.InvitationStatus.PENDING,
        'invitation_to': invitation_to.model_dump(),
        'user_status': user_status,
        'invitation_message': message,
        'redirect_url': redirect_url,
        'has_visited': False,
    }
    invitation = InvitationCreateDB(**invitation)
    return invitation.model_dump()


async def add_team_member(user_id: str, team_id: str):
    """
    Add a team member to the specified team.

    Parameters:
        user_id: The ID of the user to be added as a team member.
        team_id: The ID of the team to which the user will be added.
    """
    # create team member
    team_member = {'user_id': user_id, 'team_id': team_id}

    existing_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, {'user_id': user_id, 'team_id': team_id, 'is_deleted': False})
    if existing_team_member:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_TEAM_MEMBER_ALREADY_EXISTS)

    await core_service.create_one(Collections.TEAM_MEMBERS, data=team_member)


async def send_delegate_invitation(invitation_request: DelegateInvitationRequest, token: dict[str, Any]):
    """
    Sends invitation email to the delegate
    Args:
        invitation_request: DelegateInvitationRequest instance having the email to send the invitation to.
        token: Dictionary having user_id and user_type from auth token

    Raises:
        HTTPException: If the email already exists as a client or talent.
    """
    existing_client = await check_client(token['user_id'])

    if existing_client['is_flextern']:
        organization = await core_service.read_one(Collections.ORGANIZATION, data_filter={'org_slug_id': existing_client['org_slug_id']})
        return await send_flextern_invitation(
            FlexternInvitationRequest(email=invitation_request.email, invitation_type=enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE, org_name=organization['company_name']), token=token
        )

    # Check if a previous invitation has been sent that has not expired yet
    invitation_expiry_timestamp = date_utils.get_n_previous_day_timestamp(constants.DELEGATE_INVITATION_EXPIRY_IN_DAYS)
    previous_invitation = await core_service.read_one(Collections.EMAIL_NOTIFICATIONS, data_filter={'notification_type': 'DELEGATE_INVITATION', 'to_entity.user_id': invitation_request.email})

    if previous_invitation and previous_invitation['created_at'] > invitation_expiry_timestamp:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_INVITATION_ALREADY_SENT)

    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': invitation_request.email})
    if existing_user:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_USER_ALREADY_EXISTS)

    invitation_token, expiration_time = token_util.create_jwt_token({'invitation_by_user_id': token['user_id']}, expires_delta=timedelta(days=constants.DELEGATE_INVITATION_EXPIRY_IN_DAYS))

    invitee = Invitee(entity=enums.Entity.CLIENT, user_id=invitation_request.email, token=invitation_token)
    invited_by = InvitedBy(entity=enums.Entity.CLIENT, user_id=existing_client['user_id'])
    invitation_data = DelegateInvitationDB(invitee=invitee, invited_by=invited_by, invitation_type=invitation_request.invitation_type)
    await core_service.create_one(Collections.DELEGATE_INVITATIONS, invitation_data.model_dump())

    notification = Notification(
        'DELEGATE_INVITATION',
        to_entity_emails=[invitation_request.email],
        metadata={'first_name': existing_client['first_name'], 'company_name': existing_client['company_name'], 'invitation_token': invitation_token},
    )
    notification.send_background_notifications()

    return {'message': 'Invitation has been successfully sent.'}


async def send_flextern_invitation(invitation_request: FlexternInvitationRequest, token: dict[str, Any]):
    """
    Sends invitation email to the flexterns
    Args:
        invitation_request: FlexternInvitationRequest instance having the email to send the invitation to.
        token: Dictionary having user_id and user_type from auth token

    Raises:
        HTTPException: If the email already exists as a client or talent.
    """
    if invitation_request.invitation_type in (enums.FlexternInvitationType.FLEXTERN_CLIENT, enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE):
        invitee_type = enums.Role.CLIENT
    elif invitation_request.invitation_type == enums.FlexternInvitationType.FLEXTERN_TALENT:
        invitee_type = enums.Role.TALENT
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid invitation type')

    # Check if the user exists and has completed the mobile verification
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': invitation_request.email, 'is_deleted': False, 'checkpoint': {'$ne': enums.Checkpoint.MOBILE_VERIFICATION}})
    if existing_user:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_USER_ALREADY_EXISTS)

    org = await core_service.read_one(Collections.ORGANIZATION, data_filter={'company_name': invitation_request.org_name})
    org_slug_id = org['org_slug_id'] if org else ''

    if not org_slug_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_ORGANISATION_NOT_FOUND)

    if token['user_type'] == enums.Role.SUPER_ADMIN:
        existing_admin = await check_admin(token['user_id'])
    else:
        existing_client = await check_client(token['user_id'])

        # Verify client's organization matches the request organization
        if existing_client['org_slug_id'] != org_slug_id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_ORGANIZATION_MISMATCH)

    # Creates a user if the user doesn't exist
    await create_user(invitation_request.email, invitee_type, False, is_flextern=True, checkpoint=enums.Checkpoint.MOBILE_VERIFICATION, app_access_role=invitation_request.invitation_type)
    invitation_exists = await core_service.read_one(
        Collections.FLEXTERN_INVITATION, data_filter={'invitation_type': invitation_request.invitation_type, 'invitee.user_id': invitation_request.email, 'user_status': enums.UserStatus.REGISTERED}
    )
    if invitation_exists:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_FLEXTERN_INVITE_EXPIRED)

    if token['user_type'] == enums.Role.SUPER_ADMIN:
        existing_admin = await check_admin(token['user_id'])
    else:
        existing_client = await check_client(token['user_id'])

    # regenerating existing invites
    invitation_exists = await core_service.read_one(
        Collections.FLEXTERN_INVITATION, data_filter={'invitation_type': invitation_request.invitation_type, 'invitee.user_id': invitation_request.email, 'user_status': enums.UserStatus.UNREGISTERED}
    )

    if invitation_exists:
        invitation_token, expiration_time = token_util.create_jwt_token(
            {'invitation_by_user_id': token['user_id'], 'email_invited': invitation_request.email, 'user_type': invitation_request.invitation_type},
            expires_delta=timedelta(days=constants.FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS),
        )
        invitee = Invitee(entity=invitee_type, user_id=invitation_request.email, token=invitation_token)
        await core_service.update_one(
            Collections.FLEXTERN_INVITATION,
            data_filter={'invitee.user_id': invitation_request.email, 'invitation_type': invitation_request.invitation_type},
            update={'$set': {'invitee.token': invitation_token}},
        )
        notification = Notification(
            'FLEXTERN_INVITATION' if invitation_request.invitation_type != enums.FlexternInvitationType.FLEXTERN_CLIENT else 'FLEXTERN_INVITATION_CLIENT',
            to_entity_emails=[invitation_request.email],
            metadata={
                'first_name': existing_admin['name'] if token['user_type'] == enums.Role.SUPER_ADMIN else existing_client['first_name'],
                'company_name': org.get('company_name'),
                'invitation_token': invitation_token,
                'org_name': org.get('company_name'),
            },
        )
        notification.send_background_notifications()

        return {'message': 'Invitation has been re-generated and has been successfully sent.'}

    app_role = await core_service.read_one(Collections.APP_ROLES, data_filter={'name': invitation_request.invitation_type})
    if not app_role:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_INVALID_INVITATION_TYPE)

    user_type = app_role['user_type']

    invitation_token, expiration_time = token_util.create_jwt_token(
        {'invitation_by_user_id': token['user_id'], 'email_invited': invitation_request.email, 'user_type': user_type}, expires_delta=timedelta(days=constants.FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS)
    )

    # for flextern client invitation
    if token['user_type'] == enums.Role.SUPER_ADMIN and existing_admin:
        invitee = Invitee(entity=invitee_type, user_id=invitation_request.email, token=invitation_token)
        invited_by = InvitedByFlexternInvitation(entity=enums.Entity.SUPER_ADMIN, user_id=existing_admin['_id'])
        invitation_data = FlexternInvitationDB(invitee=invitee, invited_by=invited_by, invitation_type=invitation_request.invitation_type, org_slug_id=org_slug_id)
        await core_service.create_one(Collections.FLEXTERN_INVITATION, invitation_data.model_dump())

        notification = Notification(
            'FLEXTERN_INVITATION_CLIENT', to_entity_emails=[invitation_request.email], metadata={'name': existing_admin['name'], 'invitation_token': invitation_token, 'org_name': org['company_name']}
        )
        notification.send_background_notifications()

        return {'message': 'Invitation has been successfully sent.'}

    invitee = Invitee(entity=invitee_type, user_id=invitation_request.email, token=invitation_token)

    # check if the client is a delegate
    is_delegate = await check_delegate(existing_client['user_id'])

    if is_delegate:
        invited_by = InvitedByFlexternInvitation(entity=enums.Entity.CLIENT, user_id=is_delegate['invited_by']['user_id'], delegate_user_id=existing_client['user_id'])
    else:
        invited_by = InvitedByFlexternInvitation(entity=enums.Entity.CLIENT, user_id=existing_client['user_id'])

    invitation_data = FlexternInvitationDB(invitee=invitee, invited_by=invited_by, invitation_type=invitation_request.invitation_type, org_slug_id=org_slug_id)
    await core_service.create_one(Collections.FLEXTERN_INVITATION, invitation_data.model_dump())

    notification_data = {
        'notification_type': (
            'FLEXTERN_INVITATION'
            if invitation_request.invitation_type not in (enums.FlexternInvitationType.FLEXTERN_CLIENT, enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE)
            else 'FLEXTERN_INVITATION_CLIENT'
        ),
        'from_entity_id': token['user_id'],
        'to_entity_emails': [invitation_request.email],
        'template_keys': ['first_name', 'company_name', 'invitation_token', 'org_name'],
        'metadata': {'first_name': existing_client['first_name'], 'company_name': org.get('company_name'), 'invitation_token': invitation_token, 'org_name': org.get('company_name')},
    }
    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)
    # notification.send_background_notifications()

    if is_delegate:
        client_info = await check_client(is_delegate['invited_by']['user_id'])
        client_user = await check_user(client_info['user_id'])
        delegate_info = await check_user(token['user_id'])
        notification_data = {
            'channels': 'APP',
            'notification_type': 'DELEGATE_INVITATION_SENT',
            'from_entity_id': '',
            'to_entity_ids': [client_info['user_id']],
            'to_entity_emails': [client_user['email']],
            'metadata': {'delegate_email': delegate_info['email'], 'invitee_email': invitation_request.email},
        }
        await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)

    return {'message': 'Invitation has been successfully sent.'}


async def check_invitee_project_acceptance(existing_user: dict[str, Any], project_id: str):
    # check if the user has accepted the invitation for the project

    user_project_invite_acceptance = await core_service.query_read(
        Collections.FLEXTERN_TEAM_INFO, aggregate=[{'$match': {'project_id': project_id}}, {'$unwind': '$members'}, {'$match': {'members.user_id': existing_user['_id']}}]
    )

    return True if user_project_invite_acceptance else False


async def send_project_flextern_invitations(invitation_request: ProjectFlexternInvitationRequest, token: dict[str, Any]):
    existing_project = await check_flextern_project(invitation_request.project_id)
    if not existing_project.get('roles'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='No roles defined for this project')

    role_details = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': invitation_request.role_id})
    if not role_details:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid role ID')

    assigned_role_ids = [role.get('role_id') for role in existing_project.get('roles', [])]
    if invitation_request.role_id not in assigned_role_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='This role is not assigned to this project')

    existing_client = await check_client(token['user_id'])
    organisation = await core_service.read_one(Collections.ORGANIZATION, data_filter={'org_slug_id': existing_client['org_slug_id']})
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': invitation_request.email, 'is_deleted': False, 'account_status': enums.AccountStatus.ACTIVE})

    if existing_user and existing_user['user_type'] == enums.Role.CLIENT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client invitations are not allowed')

    required_role_count = 0
    for role in existing_project.get('roles', []):
        if role.get('role_id') == invitation_request.role_id:
            required_role_count = role.get('count', 0)
            break

    # Fetch current team members for the project
    flextern_team_info = await core_service.read_one(Collections.FLEXTERN_TEAM_INFO, data_filter={'project_id': invitation_request.project_id, 'is_deleted': False})

    current_role_count = 0
    if flextern_team_info and 'members' in flextern_team_info:
        current_role_count = sum(1 for member in flextern_team_info['members'] if member.get('role_id') == invitation_request.role_id)

    # Check if the role capacity is reached
    if current_role_count >= required_role_count:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='The capacity for this role in this project has been reached.')

    if not existing_user:
        return_data = await create_user(
            invitation_request.email, enums.Role.TALENT, False, is_flextern=True, checkpoint=enums.Checkpoint.MOBILE_VERIFICATION, app_access_role=enums.FlexternInvitationType.FLEXTERN_TALENT
        )
        existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': return_data['_id'], 'is_deleted': False})

    invitation_exists = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            'invitation_type': invitation_request.invitation_type,
            'invitee.email': invitation_request.email,
            'user_status': enums.UserStatus.REGISTERED,
            'project_id': invitation_request.project_id,
        },
    )

    #  if invitation exists check if the user hasn't accepted the invitation then
    # resend and create a new invitation_token update the
    # existing invitation and send the email if the user has accepted the invitation then raise 400 already accepted

    if invitation_exists:
        if existing_user['checkpoint'] in [enums.Checkpoint.ACCOUNT_DETAILS, enums.Checkpoint.PROFILE_DETAILS, enums.Checkpoint.COMPLETE] and await check_invitee_project_acceptance(
            existing_user, invitation_request.project_id
        ):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_FLEXTERN_PROJECT_INVITE_ACCEPTED)

    invitation_exists = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            'invitation_type': invitation_request.invitation_type,
            'invitee.email': invitation_request.email,
            'user_status': {'$in': [enums.UserStatus.UNREGISTERED, enums.UserStatus.REGISTERED]},
            'project_id': invitation_request.project_id,
        },
    )
    invitation_token, expiration_time = token_util.create_jwt_token(
        {
            'invitation_by_user_id': token['user_id'],
            'email_invited': invitation_request.email,
            'project_id': invitation_request.project_id,
            'invitation_type': invitation_request.invitation_type,
            'user_type': enums.Role.TALENT,
        },
        expires_delta=timedelta(days=constants.FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS),
    )
    if existing_user:
        invitee = Invitee(entity=enums.Role.TALENT, user_id=existing_user['_id'], token=invitation_token, token_expiry=expiration_time, email=existing_user['email'])
    else:
        invitee = Invitee(entity=enums.Role.TALENT, email=invitation_request.email, token=invitation_token, token_expiry=expiration_time)
    invited_by = InvitedBy(entity=enums.Entity.CLIENT, user_id=token['user_id'])
    invitation_data = FlexternProjectInvitationDB(
        invitee=invitee,
        invited_by=invited_by,
        invitation_type=invitation_request.invitation_type,
        org_slug_id=existing_client['org_slug_id'],
        project_id=invitation_request.project_id,
        role_id=invitation_request.role_id,
    )
    if existing_user:
        worker = Workers(user_id=existing_user['_id'])
        async with await core_service.get_session() as session:
            async with session.start_transaction():
                invitation_data.user_status = enums.UserStatus.REGISTERED
                await core_service.update_one(
                    Collections.FLEXTERN_TEAM_INFO,
                    data_filter={'project_id': invitation_request.project_id, 'org_slug_id': existing_client['org_slug_id']},
                    update={
                        '$set': {'project_id': invitation_request.project_id, 'org_slug_id': existing_client['org_slug_id']},
                        '$addToSet': {'members': {'user_id': existing_user['_id'], 'role_id': invitation_request.role_id}},
                    },
                    upsert=True,
                    session=session,
                )

                await core_service.update_many(
                    Collections.FLEXTERN_MILESTONES,
                    data_filter={'project_id': invitation_request.project_id, 'org_slug_id': existing_client['org_slug_id']},
                    update={'$addToSet': {'workers': worker.model_dump()}},
                    session=session,
                )

    else:
        await create_user(
            invitation_request.email, enums.Role.TALENT, False, is_flextern=True, checkpoint=enums.Checkpoint.MOBILE_VERIFICATION, app_access_role=enums.FlexternInvitationType.FLEXTERN_TALENT
        )

    await core_service.update_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={'invitee.email': invitation_request.email, 'project_id': invitation_request.project_id},
        update={'$set': invitation_data.model_dump()},
        upsert=True,
    )
    sender_image = await storage.get_presigned_download_url(existing_client['image_uri'], is_private=False, expires_delta=timedelta(days=constants.FLEXTERNSHIP_BLOB_EXPIRY_IN_DAYS))
    notification_data = {
        'notification_type': 'FLEXTERN_PROJECT_INVITATION',
        'from_entity_id': token['user_id'],
        'to_entity_emails': [invitation_request.email],
        'template_keys': ['department_name', 'sender_image', 'sender_name', 'org_name', 'project_name', 'client_user_id'],
        'metadata': {
            'sender_name': existing_client['first_name'] + ' ' + existing_client['last_name'],
            'sender_image': sender_image,
            'sender_type': token['user_type'],
            'project_id': invitation_request.project_id,
            'project_name': existing_project['details']['name'],
            'invitation_token': invitation_token,
            'role_name': role_details['name'],
            'org_name': organisation['company_name'],
            'department_name': existing_client['department'],
            'client_user_id': existing_client['user_id'],
        },
    }

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)
    return {'message': 'Invitation has been successfully sent.'}


async def update_project_team_allocation(project_team_allocation_request: ProjectTeamAllocationRequest):
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': project_team_allocation_request.email, 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User not found')

    existing_project = await check_flextern_project(project_team_allocation_request.project_id)
    if not existing_project:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Project not found')

    existing_invitation = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            'invitee.email': project_team_allocation_request.email,
            'project_id': project_team_allocation_request.project_id,
            'invitation_type': enums.FlexternInvitationType.FLEXTERN_PROJECT,
        },
    )
    if not existing_invitation:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invitation not found')

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(
                Collections.FLEXTERN_INVITATION,
                data_filter={
                    'invitee.email': project_team_allocation_request.email,
                    'project_id': project_team_allocation_request.project_id,
                    'invitation_type': enums.FlexternInvitationType.FLEXTERN_PROJECT,
                },
                update={'$set': {'is_assigned_to_project': True}},
                session=session,
            )
            await core_service.update_one(
                Collections.FLEXTERN_PROJECTS, data_filter={'_id': project_team_allocation_request.project_id}, update={'$set': {'is_eligible_for_start': True}}, session=session
            )


async def get_delegate_invitations(token: dict[str, Any], page: int = 1, page_size: int = 5) -> dict[str, Any]:
    """
    List all delegate invitations sent by the client.

    Args:
        token: JWT token for authentication.

    Returns:
        A dictionary containing the data of delegate invitations and their status
    """
    existing_client = await check_client(token['user_id'])
    is_flextern = existing_client.get('is_flextern', False)
    is_delegate = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={'user_status': enums.UserStatus.REGISTERED.value, 'invitee.user_id': existing_client['user_id'], 'invitation_type': enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE},
    )
    if is_delegate:
        invited_by_user_id = is_delegate['invited_by']['user_id']
    else:
        invited_by_user_id = token['user_id']
    expired_date_timestamp = date_utils.get_n_previous_day_timestamp(constants.FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS if is_flextern else constants.DELEGATE_INVITATION_EXPIRY_IN_DAYS)
    delegate_invitations_aggregate: list[dict[str, Any]] = [
        {'$match': {'invited_by.user_id': invited_by_user_id, 'invitee.user_id': {'$ne': token['user_id']}}},
        {
            '$match': {
                'invitation_type': {
                    '$in': (
                        [enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE]
                        if is_flextern
                        else [enums.DelegateInvitationType.FULL_ACCESS, enums.DelegateInvitationType.PAYMENT_DELEGATE, enums.DelegateInvitationType.LEGAL_DELEGATE]
                    )
                }
            }
        },
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'invitee.user_id', 'foreignField': 'user_id', 'as': 'client_details'}},
        {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'invitee.user_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$addFields': {
                'invitee.name': {
                    '$cond': {
                        'if': {'$or': [{'$eq': ['$client_details', {}]}, {'$not': ['$client_details']}]},
                        'then': '',
                        'else': {'$concat': ['$client_details.first_name', ' ', '$client_details.last_name']},
                    }
                },
                'invitee.email': {'$ifNull': ['$user_details.email', '$invitee.user_id']},
                'invitee.image_uri': {'$ifNull': ['$client_details.image_uri', '']},
                'status': {
                    '$cond': {
                        'if': {'$eq': ['$user_status', enums.UserStatus.REGISTERED.value]},
                        'then': enums.DelegateInvitationStatus.ACCEPTED.value,
                        'else': {
                            '$cond': {
                                'if': {'$lt': ['$updated_at', expired_date_timestamp]},
                                'then': enums.DelegateInvitationStatus.EXPIRED.value,
                                'else': enums.DelegateInvitationStatus.INVITED.value,
                            }
                        },
                    }
                },
            }
        },
        {'$project': {'client_details': 0}},
        {'$sort': {'updated_at': -1}},
    ]
    delegate_invitations = await core_service.query_read(
        Collections.FLEXTERN_INVITATION if is_flextern else Collections.DELEGATE_INVITATIONS, delegate_invitations_aggregate, page=page, page_size=page_size, paging_data=True
    )
    return delegate_invitations


async def send_bulk_delegate_invitations(file: UploadFile, token: dict) -> dict:
    """
    Process a CSV file containing email addresses and send delegate invitations.

    Args:
        file: CSV file with 'email' column
        token: JWT token for authentication

    Returns:
        dict: Summary of processed invitations
    """
    content = await file.read()
    csv_data = content.decode('utf-8')
    csv_reader = csv.DictReader(io.StringIO(csv_data))

    results = {'successful': [], 'failed': []}

    for row in csv_reader:
        try:
            email = row.get('email')
            if not email:
                continue

            invitation_request = DelegateInvitationRequest(email=email.strip())

            await send_delegate_invitation(invitation_request, token)
            results['successful'].append(email)

        except Exception as e:
            results['failed'].append({'email': email, 'error': str(e)})

    return {'total_processed': len(results['successful']) + len(results['failed']), 'successful_count': len(results['successful']), 'failed_count': len(results['failed']), 'results': results}


async def get_invitation_token(email: str, token: dict[str, Any]) -> str:
    """
    Get invitation token for a specific email/user_id

    Only clients can access this endpoint.

    Args:
        email: Email address of the user
        token: JWT token for authentication

    Returns:
        The invitation token string
    """
    if token['user_type'] != enums.Role.SUPER_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, localization.EXCEPTION_FORBIDDEN_ACCESS)

    invitation_data = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'$or': [{'invitee.user_id': email}, {'invitee.email': email}]})

    if not invitation_data:
        user_data = await core_service.read_one(Collections.USERS, data_filter={'email': email})
        if not user_data:
            raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_USER_NOT_FOUND)

        invitation_data = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.user_id': user_data['_id']})

        if not invitation_data:
            raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_INVITATION_NOT_FOUND)

    if 'invitee' not in invitation_data or 'token' not in invitation_data['invitee']:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_INVITATION_TOKEN_NOT_FOUND)

    invitation_token = invitation_data['invitee']['token']
    try:
        token_util.verify_jwt_token(invitation_token)
    except Exception:
        # Token is invalid or expired
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Invitation token is invalid or expired. Please regenerate the invitation.')

    return invitation_token
