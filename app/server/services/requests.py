# mypy: ignore-errors
# pylint: skip-file

import asyncio
from typing import Any, Optional

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorClientSession

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.models.invitations import CreateRequest, CreateRequestDB, RequestFor, RequestFrom, RequestTo
from app.server.models.rewards import CreateReferralInvitationDB, ReferralFrom, ReferralTo
from app.server.services import common
from app.server.services.validations import check_admin_for_team, check_client, check_client_org_admin, check_project, check_talent, check_team, check_team_member, resolve_user
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, token_util
from app.server.vendor import servicebus
from app.server.vendor.fcm import send_all as send_notifications

# ========================================
# Primary Functions
# ========================================


async def create_requests(params: CreateRequest, team_id: Optional[str], token: dict[str, Any]):
    """
    Create requests based on the given parameters.

    Args:
        params: An instance of CreateRequest containing the request parameters.
        team_id: The ID of the team.
        token: The authentication token.
    Returns:
        A message indicating the status of the request creation.
    """

    if len(params.requests_to.user_ids) > 25 or len(params.requests_to.team_ids) > 5 or len(params.requests_to.email_ids) > 25:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Max limit of requests is 25 for talents and 5 for teams!')

    if token['user_id'] in params.requests_to.user_ids:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Cannot send request to yourself!')

    all_requests = []
    head_message = ''
    body_message = ''
    existing_project, existing_team = {}, {}
    message = 'Request(s) sent successfully!'
    existing_user = await resolve_user(token)
    sender_name = f'{existing_user["first_name"]} {existing_user["last_name"]}'
    sender_image = existing_user['image_uri']
    sender_type = token['user_type']
    referral_invitation_type = enums.ReferralInvitationType.ORGANIC
    notification_type = ''

    if token['user_type'] == enums.Role.CLIENT.value and team_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot set team ID!')

    team_type = 'team'
    # If the talent is accessing the API.
    if team_id:
        existing_team = await check_team(team_id)
        await check_team_member(team_id, existing_user['user_id'])
        if existing_team.get('team_type') == enums.TeamType.CLUB.value:
            await check_admin_for_team(team_id, existing_user['user_id'])
            team_type = 'club'

        sender_name = existing_team['name']
        sender_image = existing_team['team_logo']
        sender_type = existing_team['team_type']

    if params.request_for.project_id:
        existing_project = await check_project(params.request_for.project_id)

    if params.request_for.team_id:
        existing_team = await check_team(params.request_for.team_id)

    # If its only the project id, then it is a project invitation
    # from the client to all the talents / teams.
    if params.request_for.project_id and not params.request_for.team_id:
        request_from = RequestFrom(user_id=existing_user['user_id'], entity=enums.Entity.CLIENT.value)
        existing_client = await check_client(existing_user['user_id'])
        if existing_project.get('org_slug_id') != existing_client.get('org_slug_id'):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Invalid client access for this project!')

        existing_client_admin = await check_client_org_admin(existing_client.get('org_slug_id'))
        notification_type = 'PROJECT_INVITATION_REQUEST'
        head_message = 'Project Invitation Request'
        last_name = existing_user['last_name']
        if existing_client_admin['_id'] != existing_client['_id']:
            last_name = f'{last_name}({existing_client_admin["first_name"]} {existing_client_admin["last_name"]})'
        body_message = f'You have been invited to join the project: {existing_project["details"]["name"]} by client: {existing_user["first_name"]} {last_name}.'
        if params.requests_to.user_ids:
            all_requests.extend(await create_requests_for_user_ids(params, request_from, enums.RequestStatus.READ_ONLY, head_message, body_message))
        if params.requests_to.team_ids:
            all_requests.extend(await create_requests_for_team_ids(params, request_from, enums.RequestStatus.READ_ONLY, head_message, body_message))
        if params.requests_to.email_ids:
            all_requests.extend(await create_requests_for_email_ids(params, request_from, enums.RequestStatus.READ_ONLY, head_message, body_message))

        referral_invitation_type = enums.ReferralInvitationType.PROJECT.value

    # If its not the team id with the a talent entity, then it is a team join request
    # from the talent to the team.
    elif not params.request_for.team_id and not params.request_for.project_id and not team_id:
        if token['user_type'] == enums.Role.CLIENT.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot send join requests!')
        # @note Currently check is not needed.
        # await check_user_profile(existing_user['user_id'], enums.Role.TALENT)
        # The talent shouldn't be able to send any requests to individual users on / off the platform.
        if params.requests_to.user_ids or params.requests_to.email_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Cannot send requests to individuals!')

        request_from = RequestFrom(user_id=existing_user['user_id'], entity=enums.Entity.TALENT.value)
        notification_type = 'TEAM_JOIN_REQUEST'
        head_message = 'Team Join Request'
        body_message = f'{existing_user["first_name"]} {existing_user["last_name"]} wants to join your team'
        existing_requests = await core_service.read_one(
            collection_name=Collections.REQUESTS, data_filter={'request_from.user_id': token['user_id'], 'request_to.team_id': params.requests_to.team_ids[0]}
        )
        if existing_requests:
            return 'Request Sent Already!'
        if params.requests_to.team_ids:
            all_requests.extend(await create_requests_for_team_ids(params, request_from, enums.RequestStatus.PENDING, head_message, body_message))

    # If its only the team id, then it is a team invitation
    # from the team to all the talents.
    elif params.request_for.team_id and not params.request_for.project_id and team_id:
        if token['user_type'] == enums.Role.CLIENT.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot send team invitations!')

        # The talent shouldn't be able to send any requests to individual users on / off the platform.
        if params.request_for.project_id or params.request_for.role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Team cannot send requests to for projects or roles!')

        request_from = RequestFrom(user_id=existing_user['user_id'], team_id=existing_team['_id'], entity=enums.Entity.TEAM.value)
        if team_type == 'club':
            notification_type = 'CLUB_INVITATION_REQUEST'
        else:
            notification_type = 'TEAM_INVITATION_REQUEST'
        head_message = f'{team_type.title()} Invitation Request'
        body_message = f'You are invited by {existing_user["first_name"]} {existing_user["last_name"]} to join the {team_type}: {existing_team["name"]}'
        if params.requests_to.user_ids:
            all_requests.extend(await create_requests_for_user_ids(params, request_from, enums.RequestStatus.PENDING, head_message, body_message))
        if params.requests_to.email_ids:
            all_requests.extend(await create_requests_for_email_ids(params, request_from, enums.RequestStatus.PENDING, head_message, body_message))

        referral_invitation_type = enums.ReferralInvitationType.TEAM.value

    # If its the team id and the project id along with the role, then it is a project team invitation
    # from the team to all the talents.
    elif params.request_for.team_id and params.request_for.project_id and team_id:
        if token['user_type'] == enums.Role.CLIENT.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Client cannot send project team invitations!')
        if params.requests_to.team_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Teams cannot be invited for project teams!')
        if not params.request_for.team_id or not params.request_for.project_id or not params.request_for.role:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Project team invitation requires team id, project id and role!')

        notification_type = 'PROJECT_TEAM_INVITATION_REQUEST'
        request_from = RequestFrom(user_id=existing_user['user_id'], team_id=existing_team['_id'], entity=enums.Entity.TEAM.value)
        head_message = f'Project {team_type.title()} Invitation Request'
        body_message = f'You are invited by {existing_user["first_name"]} {existing_user["last_name"]} to join the {team_type}: {existing_team["name"]} \
        for project: {existing_project["details"]["name"]} as a/an {params.request_for.role}'
        if params.requests_to.user_ids:
            all_requests.extend(await create_requests_for_user_ids(params, request_from, enums.RequestStatus.PENDING, head_message, body_message))
        if params.requests_to.email_ids:
            all_requests.extend(await create_requests_for_email_ids(params, request_from, enums.RequestStatus.PENDING, head_message, body_message))

        referral_invitation_type = enums.ReferralInvitationType.PROJECT_TEAM.value

    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid request, please check your parameters!')

    if all_requests:
        unregistered_email = ''
        all_requests = await core_service.create_many(Collections.REQUESTS, all_requests)
        all_requests_query = [
            {'$match': {'_id': {'$in': all_requests['ids']}}},
            {
                '$lookup': {
                    'from': Collections.USERS,
                    'let': {'user_id': '$request_to.user_id', 'email_id': '$request_to.email_id'},
                    'pipeline': [{'$match': {'$expr': {'$or': [{'$cond': {'if': {'$eq': ['$$user_id', None]}, 'then': {'$eq': ['$email', '$$email_id']}, 'else': {'$eq': ['$_id', '$$user_id']}}}]}}}],
                    'as': 'user_details',
                }
            },
            {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.TEAM_INFO,
                    'let': {'to_team_id': '$request_to.team_id'},
                    'pipeline': [{'$match': {'$expr': {'$or': [{'$eq': ['$_id', '$$to_team_id']}]}}}],
                    'as': 'team_details',
                }
            },
            {'$unwind': {'path': '$team_details', 'preserveNullAndEmptyArrays': True}},
        ]
        all_requests = await core_service.query_read_all(Collections.REQUESTS, aggregate=all_requests_query)
        for request in all_requests:
            token_payload = {'request_id': request['_id']}
            custom_payload: dict[str, Any] = {**token_payload}

            if request['user_status'] == enums.UserStatus.UNREGISTERED.value:
                unregistered_email = request['request_to']['email_id']
                referral = CreateReferralInvitationDB(
                    referral_from=ReferralFrom(user_id=token['user_id'], user_type=token['user_type']).model_dump(),
                    referral_to=ReferralTo(email=unregistered_email).model_dump(),
                    invitation_type=referral_invitation_type,
                ).model_dump()
                existing_referral = await core_service.create_one(Collections.REFERRAL_INVITATIONS, referral)
                token_payload.update({'referral_id': existing_referral['_id'], 'referral_invitation_type': existing_referral['invitation_type'], 'referred_email': unregistered_email})

            # request_token, _expires_at = token_util.create_jwt_token(payload=token_payload, expires_delta=timedelta(days=30))

            if unregistered_email:
                notification_data = {
                    'notification_type': notification_type,
                    'from_entity_id': token['user_id'],
                    'to_entity_emails': [unregistered_email],
                    'metadata': create_request_metadata(sender_name, sender_image, sender_type, request, existing_project, custom_payload),
                }
                # notification = Notification(
                #     notification_type=notification_type,
                #     from_entity_id=token['user_id'],
                #     to_entity_emails=[unregistered_email],
                #     metadata=create_request_metadata(sender_name, sender_image, sender_type, request, existing_project, custom_payload),
                # )
            else:
                notification_data = {
                    'notification_type': notification_type,
                    'from_entity_id': token['user_id'],
                    'to_entity_ids': [request['request_to']['user_id']],
                    'metadata': create_request_metadata(sender_name, sender_image, sender_type, request, existing_project, custom_payload),
                }
                # notification = Notification(
                #     notification_type=notification_type,
                #     from_entity_id=token['user_id'],
                #     to_entity_ids=[request['request_to']['user_id']],
                #     metadata=create_request_metadata(sender_name, sender_image, sender_type, request, existing_project, custom_payload),
                # )
            await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)
            # notification.send_background_notifications()
    else:
        message = 'No requests sent!'

    return message


def create_request_metadata(sender_name: str, sender_image: str, sender_type: str, request: dict[str, Any], existing_project: dict[str, Any], custom_payload: dict[str, Any]):
    return {
        'sender_name': sender_name,
        'sender_image': sender_image,
        'sender_type': sender_type,
        'group_name': request.get('team_details').get('name') if request.get('team_details') else '',
        'group_logo': request.get('team_details').get('team_logo') if request.get('team_details') else '',
        'group_type': request.get('team_details').get('team_type') if request.get('team_details') else '',
        'project_id': existing_project['_id'] if existing_project else '',
        'project_name': existing_project['details']['name'] if existing_project else '',
        'switch_team_id': request['request_to']['team_id'],
        'entity': request.get('team_details').get('team_type') if request.get('team_details') else enums.Entity.TALENT.value,
        'role_name': request['request_for']['role'],
        **custom_payload,
    }


async def accept_request(request_id: str, team_id: Optional[str], token: dict[str, Any]):
    """
    Accepts a request and updates the request status to ACCEPTED.
    Only a talent or a team member can accept a request.

    Args:
        request_id: The ID of the request to accept.
        team_id: The ID of the team associated with the request (optional).
        token: The authentication token containing the user ID.
    Returns:
        A success message indicating that the request has been accepted.
    """

    current_date_in_epochs = date_utils.get_current_timestamp()
    existing_talent = await check_talent(token['user_id'])
    notification_type = 'TEAM_JOIN_REQUEST_ACCEPTED'
    team, entity, team_name, project_name = {}, '', '', ''

    if team_id:
        await check_team(team_id)
        await check_team_member(team_id, existing_talent['user_id'])

    existing_request = await core_service.read_one(Collections.REQUESTS, {'_id': request_id, 'is_deleted': False})
    if not existing_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_REQUEST_NOT_FOUND)
    if existing_request['request_status'] in [enums.RequestStatus.INACTIVE.value, enums.RequestStatus.READ_ONLY.value, enums.RequestStatus.ACCEPTED.value, enums.RequestStatus.REJECTED.value]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f'Request is {existing_request["request_status"]}')
    if existing_request['request_to']['user_id'] != token['user_id']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Invalid access to request')

    talent_name = existing_talent['first_name'] + ' ' + existing_talent['last_name']
    switch_team_id = existing_request.get('request_to').get('team_id')
    if switch_team_id:
        team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': switch_team_id})
        entity = team['team_type']
        team_name = team['name']

    async with await core_service.get_session() as session:
        async with session.start_transaction():

            # TEAM INVITATION REQUEST ACCEPTANCE: The talent is accepting the request from a team member to join their team
            if existing_request['request_for']['team_id']:
                notification_type = 'TEAM_INVITATION_REQUEST_ACCEPTED'
                team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': existing_request['request_for']['team_id']})
                entity = enums.Entity.TALENT
                team_name = team['name']

                await add_team_member(existing_talent['user_id'], existing_request['request_for']['team_id'], session, existing_request['request_for']['member_type'])

                # PROJECT TEAM INVITATION REQUEST ACCEPTANCE: The talent is accepting the request for working on a project from a team member
                if existing_request['request_for']['project_id'] and existing_request['request_for']['team_id'] and existing_request['request_for']['role']:
                    notification_type = 'PROJECT_TEAM_INVITATION_REQUEST_ACCEPTED'
                    project = await core_service.read_one(Collections.PROJECTS, {'_id': existing_request['request_for']['project_id']})
                    project_name = project['details']['name']

                    existing_bid = await core_service.read_one(
                        Collections.BIDS, {'project_id': existing_request['request_for']['project_id'], 'bid_by.entity_id': existing_request['request_for']['team_id'], 'is_deleted': False}
                    )
                    if not existing_bid:
                        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_BID_NOT_FOUND)

                    existing_worker = list(filter_list(existing_bid['workers'], 'role', existing_request['request_for']['role']))
                    if existing_worker and existing_worker[0]['accepted_date']:
                        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Role has been already accepted!')

                    await core_service.update_one(
                        collection_name=Collections.BIDS,
                        data_filter={'_id': existing_bid['_id'], 'workers.role': existing_request['request_for']['role']},
                        update={
                            '$set': {
                                'workers.$.user_id': existing_talent['user_id'],
                                'workers.$.first_name': existing_talent['first_name'],
                                'workers.$.last_name': existing_talent['last_name'],
                                'workers.$.accepted_date': current_date_in_epochs,
                            }
                        },
                        session=session,
                    )

                    await core_service.update_many(
                        collection_name=Collections.MILESTONES,
                        data_filter={'bid_id': existing_bid['_id'], 'workers.role': existing_request['request_for']['role']},
                        update={
                            '$set': {
                                'workers.$.user_id': existing_talent['user_id'],
                                'workers.$.first_name': existing_talent['first_name'],
                                'workers.$.last_name': existing_talent['last_name'],
                                'workers.$.accepted_date': current_date_in_epochs,
                            }
                        },
                        session=session,
                    )

                    await core_service.update_many(
                        collection_name=Collections.PROJECT_DOCUMENTS,
                        data_filter={
                            'project_id': existing_request['request_for']['project_id'],
                            'bid_id': existing_bid['_id'],
                            'status': enums.DocumentStatus.ACTIVE.value,
                            'signatures.role': existing_request['request_for']['role'],
                        },
                        update={
                            '$set': {
                                'signatures.$.first_name': existing_talent['first_name'],
                                'signatures.$.last_name': existing_talent['last_name'],
                                'signatures.$.user_id': existing_talent['user_id'],
                                'signatures.$.accepted_date': current_date_in_epochs,
                                'signatures.$.is_signed': False,
                                'signatures.$.signed_on': 0,
                            }
                        },
                        session=session,
                    )

                    await update_secondary_status_for_invited_talent(project, existing_bid, existing_talent['user_id'], session)
            else:
                # TEAM JOIN REQUEST ACCEPTANCE: The team member is accepting the request for the talent to join the team
                await add_team_member(existing_request['request_from']['user_id'], team_id, session)

            await core_service.update_one(
                Collections.REQUESTS, data_filter={'_id': existing_request['_id']}, update={'$set': {'request_status': enums.RequestStatus.ACCEPTED.value, 'has_visited': True}}, session=session
            )

    sender_id = existing_request['request_to']['user_id']
    recipient_id = existing_request['request_from']['user_id']

    notification_data = {
        'notification_type': notification_type,
        'from_entity_id': sender_id,
        'to_entity_ids': [recipient_id],
        'metadata': {'request_id': existing_request['_id'], 'talent_name': talent_name, 'team_name': team_name, 'project_name': project_name, 'switch_team_id': switch_team_id, 'entity': entity},
    }

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)

    # notification = Notification(
    #     notification_type=notification_type,
    #     from_entity_id=sender_id,
    #     to_entity_ids=[recipient_id],
    #     metadata={'request_id': existing_request['_id'], 'talent_name': talent_name, 'team_name': team_name, 'project_name': project_name, 'switch_team_id': switch_team_id, 'entity': entity},
    # )
    # notification.send_background_notifications()

    return 'Congratulations! You have accepted the request!'


async def reject_request(request_id: str, team_id: Optional[str], token: dict[str, Any]):
    """
    Rejects a request.

    Args:
        request_id: The ID of the request to be rejected.
        team_id: The ID of the team associated with the request (optional).
        token: The user's authentication token.
    Returns:
        A message indicating that the request has been rejected.
    """

    # Only a talent or a team member can reject a request.
    existing_talent = await check_talent(token['user_id'])
    notification_type = 'TEAM_JOIN_REQUEST_REJECTED'
    team, entity, team_name, project_name = {}, '', '', ''

    if team_id:
        await check_team(team_id)
        await check_team_member(team_id, existing_talent['user_id'])

    existing_request = await core_service.read_one(Collections.REQUESTS, {'_id': request_id, 'is_deleted': False})
    if not existing_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_REQUEST_NOT_FOUND)

    talent_name = existing_talent['first_name'] + ' ' + existing_talent['last_name']
    switch_team_id = existing_request.get('request_to').get('team_id')
    if switch_team_id:
        team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': switch_team_id})
        entity = team['team_type']
        team_name = team['name']

    if existing_request['request_for']['team_id']:
        notification_type = 'TEAM_INVITATION_REQUEST_REJECTED'
        team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': existing_request['request_for']['team_id']})
        entity = enums.Entity.TALENT
        team_name = team['name']

    if existing_request['request_for']['project_id'] and existing_request['request_for']['team_id'] and existing_request['request_for']['role']:
        notification_type = 'PROJECT_TEAM_INVITATION_REQUEST_REJECTED'
        project = await core_service.read_one(Collections.PROJECTS, {'_id': existing_request['request_for']['project_id']})
        project_name = project['details']['name']

    # To accept the request, the request should always be in PENDING status.
    if existing_request['request_status'] != enums.RequestStatus.PENDING.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='You have already made a decision regarding this request!')

    # Validate if the request is accessed by the entity it was sent to in the first place.
    if not team_id:
        if existing_talent['user_id'] != existing_request['request_to']['user_id']:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid access to request!')
    else:
        if existing_talent['user_id'] != existing_request['request_to']['user_id'] or team_id != existing_request['request_to']['team_id']:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid access to request!')

    from_user = await core_service.read_one(Collections.USERS, {'_id': existing_request['request_from']['user_id'], 'is_deleted': False})
    if not from_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='The user who sent the request does not exist!')

    await core_service.update_one(Collections.REQUESTS, data_filter={'_id': existing_request['_id']}, update={'$set': {'request_status': enums.RequestStatus.REJECTED.value, 'has_visited': True}})

    sender_id = existing_request['request_to']['user_id']
    recipient_id = existing_request['request_from']['user_id']

    notification_data = {
        'notification_type': notification_type,
        'from_entity_id': sender_id,
        'to_entity_ids': [recipient_id],
        'metadata': {'request_id': existing_request['_id'], 'talent_name': talent_name, 'team_name': team_name, 'project_name': project_name, 'switch_team_id': switch_team_id, 'entity': entity},
    }

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)

    # notification = Notification(
    #     notification_type=notification_type,
    #     from_entity_id=sender_id,
    #     to_entity_ids=[recipient_id],
    #     metadata={'request_id': existing_request['_id'], 'talent_name': talent_name, 'team_name': team_name, 'project_name': project_name, 'switch_team_id': switch_team_id, 'entity': entity},
    # )
    # notification.send_background_notifications()

    return 'You have rejected the request!'


async def validate_request_token(request_token: str):
    """
    Validates a request token.

    Args:
        request_token: The request token to be validated.
    Returns:
        The decoded data from the token.
    """

    try:
        decoded_data = token_util.verify_jwt_token(request_token)
    except:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_TOKEN_EXPIRED)
    email_invited = decoded_data['email_invited']
    user = None
    if email_invited:
        user = await core_service.read_one(Collections.USERS, data_filter={'email': email_invited, 'is_deleted': False})
    if user and user['checkpoint'] in [enums.Checkpoint.ACCOUNT_DETAILS, enums.Checkpoint.PROFILE_DETAILS, enums.Checkpoint.COMPLETE]:
        decoded_data['user_status'] = enums.UserStatus.REGISTERED.value
    else:
        decoded_data['user_status'] = enums.UserStatus.UNREGISTERED.value
    decoded_data['checkpoint'] = user['checkpoint'] if user else enums.Checkpoint.MOBILE_VERIFICATION.value
    return decoded_data


async def check_logged_user_with_invitation_token(request_token: str, user_id: str):
    try:
        decoded_data = token_util.verify_jwt_token(request_token)
    except:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_TOKEN_EXPIRED)
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id, 'is_deleted': False})
    if user_details['email'] != decoded_data['email_invited']:
        return False
    return True


async def get_request(request_id: str, token: dict[str, Any]):
    """
    Get a request by request ID and token.

    Args:
        request_id: The ID of the request.
        token: The authentication token.
    Returns:
        dict: The request data.
    """

    data = {}

    await resolve_user(token)

    existing_request = await core_service.read_one(Collections.REQUESTS, {'_id': request_id, 'is_deleted': False})
    if not existing_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_REQUEST_NOT_FOUND)

    if existing_request['head_message'] == 'Project Invitation Request':
        request_from = await check_client(existing_request['request_from']['user_id'])
        is_org_admin = request_from.get('is_org_admin')
        role = request_from['title'] + ' of ' + request_from['company_name'] if is_org_admin else ' '
        existing_client_admin = await check_client_org_admin(request_from['org_slug_id'])
        last_name = request_from['last_name']
        if existing_client_admin['_id'] != request_from['_id']:
            last_name = f'{last_name}({existing_client_admin["first_name"]} {existing_client_admin["last_name"]})'

        data['request_from'] = {
            'user_id': request_from['user_id'],
            'first_name': request_from['first_name'],
            'last_name': last_name,
            'image_uri': request_from['image_uri'],
            'role': role,
            'user_type': 'CLIENT',
        }
        request_for = await check_project(existing_request['request_for']['project_id'])
        data['request_for'] = {'project_id': request_for['_id'], 'project_name': request_for['details']['name'], 'project_description': request_for['details']['description']}
        data['request_type'] = 'Project Invitation Request'

    elif existing_request['head_message'] == 'Team Join Request':
        request_from = await check_talent(existing_request['request_from']['user_id'])
        role = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': request_from['role'], 'is_deleted': False})
        data['request_from'] = {
            'user_id': request_from['user_id'],
            'first_name': request_from['first_name'],
            'last_name': request_from['last_name'],
            'image_uri': request_from['image_uri'],
            'role': role['name'] if role else '',
            'user_type': 'TALENT',
        }
        request_for = await check_team(existing_request['request_to']['team_id'])
        data['request_for'] = {'team_id': request_for['_id'], 'team_name': request_for['name'], 'team_introduction': request_for['introduction'], 'team_logo': request_for['team_logo']}
        data['request_type'] = 'Team Join Request'

    elif existing_request['head_message'] == 'Team Invitation Request' or existing_request['head_message'] == 'Club Invitation Request':
        request_from_talent = await check_talent(existing_request['request_from']['user_id'])
        role = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': request_from_talent['role'], 'is_deleted': False})
        data['request_from'] = {
            'user_id': request_from_talent['user_id'],
            'first_name': request_from_talent['first_name'],
            'last_name': request_from_talent['last_name'],
            'image_uri': request_from_talent['image_uri'],
            'role': role['name'] if role else '',
            'user_type': 'TEAM',
        }
        request_from_team = await check_team(existing_request['request_from']['team_id'])
        data['request_from'].update(
            {'team_id': request_from_team['_id'], 'team_name': request_from_team['name'], 'team_introduction': request_from_team['introduction'], 'team_logo': request_from_team['team_logo']}
        )
        data['request_for'] = {
            'team_id': request_from_team['_id'],
            'team_name': request_from_team['name'],
            'team_introduction': request_from_team['introduction'],
            'team_logo': request_from_team['team_logo'],
        }
        data['request_type'] = 'Team Invitation Request'

    elif existing_request['head_message'] == 'Project Team Invitation Request' or existing_request['head_message'] == 'Project Club Invitation Request':
        request_from_talent = await check_talent(existing_request['request_from']['user_id'])
        role = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': request_from_talent['role'], 'is_deleted': False})
        data['request_from'] = {
            'user_id': request_from_talent['user_id'],
            'first_name': request_from_talent['first_name'],
            'last_name': request_from_talent['last_name'],
            'image_uri': request_from_talent['image_uri'],
            'role': role['name'] if role else '',
            'user_type': 'PROJECT_TEAM',
        }
        request_from_team = await check_team(existing_request['request_from']['team_id'])
        data['request_from'].update(
            {'team_id': request_from_team['_id'], 'team_name': request_from_team['name'], 'team_introduction': request_from_team['introduction'], 'team_logo': request_from_team['team_logo']}
        )
        request_for = await check_project(existing_request['request_for']['project_id'])
        # @note More information might be needed with role.
        data['request_for'] = {
            'project_id': request_for['_id'],
            'project_name': request_for['details']['name'],
            'project_description': request_for['details']['description'],
            'project_role': existing_request['request_for']['role'],
        }
        data['request_type'] = 'Project Team Invitation Request'

    data['message'] = existing_request['message']
    data['request_status'] = existing_request['request_status']
    data['created_at'] = existing_request['created_at']
    data['request_id'] = request_id

    return data


async def get_all_sent_requests(project_id: Optional[str], team_id: Optional[str], page: int, page_size: int, token: dict[str, Any]):
    """
    A description of the entire function, its parameters, and its return types.

    Args:
        project_id: The ID of the project to filter requests by.
        team_id: The ID of the team to filter requests by.
        page: The page number of the results.
        page_size: The number of results per page.
        token: The authentication token.
    Returns:
        The existing requests that match the provided parameters.
    """

    # existing_user = await resolve_user(token)
    user_id = token['user_id']
    user_type = token['user_type']
    if user_type == enums.Role.CLIENT:
        if not project_id:
            return {}
        else:
            aggregate_query: list[dict[str, Any]] = [{'$match': {'$and': [{'is_deleted': False}, {'request_from.user_id': user_id}, {'request_for.project_id': project_id}]}}]
    else:
        if team_id:
            team_id = str(team_id)
            await check_team_member(team_id, user_id)
            if project_id:
                aggregate_query = [{'$match': {'$and': [{'is_deleted': False}, {'request_from.team_id': team_id}, {'request_for.project_id': project_id}]}}]
            else:
                aggregate_query = [{'$match': {'$and': [{'is_deleted': False}, {'request_from.team_id': team_id}, {'request_for.team_id': team_id}]}}]
        else:
            aggregate_query = [{'$match': {'$and': [{'is_deleted': False}, {'request_from.user_id': user_id}, {'request_to.team_id': team_id}]}}]

    aggregate_query.extend(
        [
            {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'request_to.user_id', 'foreignField': 'user_id', 'as': 'send_to_talent'}},
            {'$unwind': {'path': '$send_to_talent', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'request_to.user_id', 'foreignField': 'user_id', 'as': 'send_to_client'}},
            {'$unwind': {'path': '$send_to_client', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'send_to': {'$ifNull': ['$send_to_talent', '$send_to_client']}}},
            {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'send_to.role', 'foreignField': '_id', 'as': 'send_to.role'}},
            {'$unwind': {'path': '$send_to.role', 'preserveNullAndEmptyArrays': True}},
            {'$project': REQUEST_PROJECTION},
        ]
    )
    return await core_service.query_read(Collections.REQUESTS, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def get_all_received_requests(team_id: Optional[str], page: int, page_size: int, token: dict[str, Any]):
    user_id = token['user_id']
    if team_id:
        team_id = str(team_id)
        await check_team_member(team_id, user_id)
        aggregate_query: list[str, Any] = [{'$match': {'$and': [{'is_deleted': False}, {'request_to.team_id': team_id}]}}]
    else:
        aggregate_query: list[str, Any] = [{'$match': {'$and': [{'is_deleted': False}, {'request_to.user_id': user_id}]}}]
    return await core_service.query_read(Collections.REQUESTS, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


# ========================================
# Helper Functions
# ========================================


async def create_requests_for_user_ids(params: CreateRequest, request_from: RequestFrom, request_status: enums.RequestStatus, head_message: str, body_message: str):
    """
    Creates requests for a list of user IDs.

    Args:
        params: The parameters for creating the requests.
        request_from: The source of the requests.
        request_status: The status of the requests.
        head_message: The head message for the requests.
        body_message: The body message for the requests.
    Returns:
        A list of request payloads.
    """

    requests = []
    is_team_member = {}
    for user_id in params.requests_to.user_ids:
        if params.request_for.team_id:
            is_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': params.request_for.team_id, 'user_id': user_id, 'is_deleted': False})
        request_payload = CreateRequestDB(
            head_message=head_message,
            body_message=body_message,
            message=params.message,
            request_from=request_from.model_dump(),
            request_to=RequestTo(user_id=user_id, team_id=is_team_member.get('team_id', '')).model_dump(),
            request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id, role=params.request_for.role, member_type=params.request_for.member_type).model_dump(),
            request_status=request_status,
        ).model_dump()
        requests.append(request_payload)

    return requests


async def create_requests_for_team_ids(params: CreateRequest, request_from: RequestFrom, request_status: enums.RequestStatus, head_message: str, body_message: str):
    """
    Create requests for team IDs.

    Args:
        params: The parameters for creating the requests.
        request_from: The entity making the request.
        request_status: The status of the request.
        head_message: The head message for the requests.
        body_message: The body message for the requests.
    Returns:
        The list of created requests.
    """

    requests = []
    is_team_member = {}
    for team_id in params.requests_to.team_ids:
        is_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'user_id': request_from.user_id, 'is_deleted': False})
        if not is_team_member:
            existing_team_members = await core_service.read_many(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'is_deleted': False})
            requests_payload = [
                CreateRequestDB(
                    head_message=head_message,
                    body_message=body_message,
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


async def create_requests_for_email_ids(params: CreateRequest, request_from: RequestFrom, request_status: enums.RequestStatus, head_message: str, body_message: str):
    """
    Create requests for email IDs.

    Args:
        params: The parameters for creating requests.
        request_from: The source of the request.
        request_status: The status of the request.
        head_message: The head message for the requests.
        body_message: The body message for the requests.
    Returns:
        A list of request payloads.
    """

    requests = []
    is_team_member = {}
    for email_id in params.requests_to.email_ids:
        request_payload = CreateRequestDB(
            head_message=head_message,
            body_message=body_message,
            message=params.message,
            request_from=request_from.model_dump(),
            request_to=RequestTo(email_id=email_id).model_dump(),
            request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id, role=params.request_for.role, member_type=params.request_for.member_type).model_dump(),
            user_status=enums.UserStatus.UNREGISTERED.value,
            request_status=request_status,
        ).model_dump()
        registered_user = await core_service.read_one(Collections.USERS, data_filter={'email': email_id, 'checkpoint': enums.Checkpoint.COMPLETE.value, 'is_deleted': False})
        if registered_user:
            if params.request_for.team_id:
                is_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': params.request_for.team_id, 'user_id': registered_user['_id'], 'is_deleted': False})
            request_payload['request_to']['email_id'] = ''
            request_payload['request_to']['user_id'] = registered_user['_id']
            request_payload['request_to']['team_id'] = is_team_member.get('team_id', '')
            request_payload['user_status'] = enums.UserStatus.REGISTERED.value
        requests.append(request_payload)

    return requests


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


async def add_team_member(user_id: str, team_id: str, session: Any, member_type: str = enums.TeamMemberType.MEMBER.value):
    """
    Adds a team member to a specific team.

    Args:
        user_id: The ID of the user to add as a team member.
        team_id: The ID of the team to add the user to.
        session: The session object for the database connection.
    Returns:
        None
    """

    await core_service.update_one(
        Collections.TEAM_MEMBERS,
        data_filter={'user_id': user_id, 'team_id': team_id, 'is_deleted': False},
        update={'$set': {'user_id': user_id, 'team_id': team_id, 'member_type': member_type}},
        upsert=True,
        session=session,
    )


REQUEST_PROJECTION = {
    'send_to': {'first_name': 1, 'last_name': 1, 'image_uri': 1, 'role': 1, 'rating': 1, 'user_id': 1, 'projects_worked_on_count': 1},
    'created_at': 1,
    'status': '$request_status',
    'request_for': {'role': 1},
}


async def send_team_member_added_notification(team_id: str, user_id: str):
    """
    Sends a team member added notification to a team.

    Args:
        team_id: The ID of the team to send the notification to.
        user_id: The ID of the user to send the notification to.
    Returns:
        None
    """

    team_members = await core_service.read_many(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'is_deleted': False})
    team_member_ids = [member['user_id'] for member in team_members]
    head_message = 'Team Member Added'
    user_details = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id, 'is_deleted': False})
    body_message = f'New team member {user_details["first_name"]} {user_details["last_name"]} added.'
    asyncio.create_task(
        send_notifications(
            title=head_message, message=body_message, topics=team_member_ids, custom_payload={'priority': enums.NotificationPriority.PRIORITY_2.value, 'team_id': team_id, 'switch_team_id': team_id}
        )
    )


def filter_list(search_list, search_key, search_value):
    def iterator_func(iterable):
        for _, _ in iterable.items():
            if iterable[search_key] == search_value:
                return True
        return False

    return filter(iterator_func, search_list)


async def update_secondary_status_for_invited_talent(existing_project: dict[str, Any], existing_bid: dict[str, Any], user_id: str, session: AsyncIOMotorClientSession = None):
    existing_document = await core_service.read_many(
        Collections.PROJECT_DOCUMENTS,
        data_filter={
            'project_id': existing_project['_id'],
            'bid_id': existing_bid['_id'],
            'sent_by': existing_project['client_user_id'],
            'doc_type': {'$in': ['NDA', 'CONTRACT']},
            'status': {'$in': [enums.DocumentStatus.ACTIVE, enums.DocumentStatus.SIGNED]},
            'is_deleted': False,
        },
    )
    current_timestamp = date_utils.get_current_timestamp()
    talent_secondary_status = enums.SecondaryStatus.BID_SUBMITTED
    # Check client has signed nda or contract
    if existing_document:
        doc_types = [doc['doc_type'] for doc in existing_document]

        # check client has signed the contract or nda
        if 'CONTRACT' in doc_types or 'NDA' in doc_types:
            talent_secondary_status = enums.SecondaryStatus.SIGN_NDA if existing_project['nda']['is_nda'] else enums.SecondaryStatus.SIGN_CONTRACT

    else:
        bid_timeline = existing_bid.get('timeline')
        last_action = bid_timeline[-1].get('action') if bid_timeline else None
        if last_action == enums.BidAction.BID_REVIEWED:
            talent_secondary_status = enums.SecondaryStatus.BID_IN_REVIEW
        elif last_action == enums.BidAction.BID_CHANGE_REQUEST:
            talent_secondary_status = enums.SecondaryStatus.BID_CHANGE_REQUEST

    await common.update_secondary_status([user_id], existing_project, current_timestamp, talent_secondary_status, session=session)
