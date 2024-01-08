# mypy: ignore-errors
# pylint: skip-file

import asyncio
from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, status

from app.server.database import core_data as core_service
from app.server.models.invitations import CreateRequest, CreateRequestDB, RequestFor, RequestFrom, RequestTo
from app.server.models.rewards import CreateReferralInvitationDB, ReferralFrom, ReferralTo
from app.server.services.validations import check_admin_for_team, check_client, check_project, check_talent, check_team, check_team_member, resolve_user
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, template_util, token_util
from app.server.vendor.email import send_email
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

    all_requests = []
    head_message = ''
    body_message = ''
    message = 'Request(s) sent successfully!'
    existing_user = await resolve_user(token)
    referral_invitation_type = enums.ReferralInvitationType.ORGANIC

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

    # If its only the project id, then it is a project invitation
    # from the client to all the talents / teams.
    if params.request_for.project_id and not params.request_for.team_id:

        existing_project = await check_project(params.request_for.project_id)
        request_from = RequestFrom(user_id=existing_user['user_id'], entity=enums.Entity.CLIENT.value)

        if existing_project['client_user_id'] != existing_user['user_id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Invalid client access for this project!')

        # notification_type = 'PROJECT_INVITATION_REQUEST'
        head_message = 'Project Invitation Request'
        body_message = f'You have been invited to join the project: {existing_project["details"]["name"]} by client: {existing_user["first_name"]} {existing_user["last_name"]}.'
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
        # notification_type = 'TEAM_JOIN_REQUEST'
        head_message = 'Team Join Request'
        body_message = f'{existing_user["first_name"]} {existing_user["last_name"]} wants to join your team'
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

        existing_team = await check_team(params.request_for.team_id)
        request_from = RequestFrom(user_id=existing_user['user_id'], team_id=existing_team['_id'], entity=enums.Entity.TEAM.value)
        # if team_type == 'club':
        #     notification_type = 'CLUB_INVITATION_REQUEST'
        # else:
        #     notification_type = 'TEAM_INVITATION_REQUEST'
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

        existing_project = await check_project(params.request_for.project_id)
        existing_team = await check_team(params.request_for.team_id)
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

    # Create all the requests in the database.
    if all_requests:
        request_email = ''

        for request in all_requests:

            new_request = await core_service.create_one(Collections.REQUESTS, request)
            # Email and notification is only sent when the record is created.
            if new_request:
                token_payload = {'request_id': new_request['_id'], 'user_status': new_request['user_status'], 'head_message': new_request['head_message']}
                custom_payload: dict[str, Any] = {
                    'request_status': new_request['request_status'],
                    'request_type': new_request['request_type'],
                    'request_from': new_request['request_from'],
                    'request_to': new_request['request_to'],
                    'request_for': new_request['request_for'],
                    'switch_team_id': new_request['request_to']['team_id'],
                    'team_id': new_request['request_to']['team_id'],
                    **token_payload,
                }
                if new_request['user_status'] == enums.UserStatus.REGISTERED.value:
                    new_user = await core_service.read_one(Collections.USERS, data_filter={'_id': new_request['request_to']['user_id'], 'is_deleted': False})
                    if new_user:
                        request_email = new_user['email']

                elif request['user_status'] == enums.UserStatus.UNREGISTERED.value:
                    request_email = request['request_to']['email_id']
                    referral = CreateReferralInvitationDB(
                        referral_from=ReferralFrom(user_id=token['user_id'], user_type=token['user_type']).dict(),
                        referral_to=ReferralTo(email=request_email).dict(),
                        invitation_type=referral_invitation_type,
                        redirect_url='',
                    ).dict()
                    existing_referral = await core_service.create_one(Collections.REFERRAL_INVITATIONS, referral)
                    token_payload.update({'referral_id': existing_referral['_id'], 'referral_invitation_type': existing_referral['invitation_type'], 'referred_email': request_email})

                jwt_token, _expires_at = token_util.create_jwt_token(payload=token_payload, expires_delta=timedelta(days=30))
                request_link = f'{request["redirect_url"]}?data={jwt_token}'
                template_body = await template_util.get_template(
                    'app/server/templates/requests.html', message=params.message, head_message=request['head_message'], body_message=request['body_message'], request_link=request_link
                )
                asyncio.create_task(send_email(recipients=[request_email], subject=request['head_message'], body=template_body, is_html=True))
                asyncio.create_task(
                    send_notifications(
                        title=request['head_message'],
                        message=request['body_message'],
                        topics=[request['request_to']['user_id']],
                        custom_payload={'priority': enums.NotificationPriority.PRIORITY_2.value, **custom_payload},
                    )
                )
    else:
        message = 'No requests sent!'

    return message


async def accept_request(request_id: str, team_id: Optional[str], token: dict[str, Any]):
    """
    Accepts a request and updates the request status to ACCEPTED.

    Args:
        request_id: The ID of the request to accept.
        team_id: The ID of the team associated with the request (optional).
        token: The authentication token containing the user ID.
    Returns:
        A success message indicating that the request has been accepted.
    """

    # Only a talent or a team member can accept a request.
    existing_talent = await check_talent(token['user_id'])
    current_date_in_epochs = date_utils.get_current_timestamp()

    if team_id:
        await check_team(team_id)
        await check_team_member(team_id, existing_talent['user_id'])

    existing_request = await core_service.read_one(Collections.REQUESTS, {'_id': request_id, 'is_deleted': False})
    if not existing_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_REQUEST_NOT_FOUND)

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

    async with await core_service.get_session() as session:
        async with session.start_transaction():

            # This will go inside the emails and notifications.
            head_message = ''
            body_message = ''

            # The team member is accepting the request for the talent to join. JOIN REQUEST ACCEPTANCE
            if team_id:
                existing_team = await check_team(team_id)
                head_message = 'Team Join Request'
                body_message = f'Congratulations! You are now a member of the team: {existing_team["name"]}.'
                # @note Currently check is not needed.
                # await check_user_profile(existing_talent['user_id'], enums.Role.TALENT)
                await add_team_member(existing_request['request_from']['user_id'], team_id, session)
                await core_service.update_many(
                    Collections.REQUESTS,
                    data_filter={'_id': {'$ne': existing_request['_id']}, 'request_from.user_id': existing_request['request_from']['user_id'], 'request_to.team_id': team_id, 'is_deleted': False},
                    update={'$set': {'request_status': enums.RequestStatus.INACTIVE.value}},
                    session=session,
                )
                await send_team_member_added_notification(team_id, existing_request['request_from']['user_id'])

            # The single talent is accepting the request to join the team or team and project. INVITATION REQUEST ACCEPTANCE
            elif existing_request['request_for']['team_id']:
                existing_team = await check_team(existing_request['request_for']['team_id'])
                # @note Currently check is not needed.
                # await check_user_profile(existing_talent['user_id'], enums.Role.TALENT)
                if existing_team.get('team_type') == enums.TeamType.CLUB.value:
                    head_message = 'Club Invitation Request'
                    body_message = f'Congratulations! Your invitation request was accepted by {existing_talent["first_name"]} {existing_talent["last_name"]} to join the club: {existing_team["name"]}.'
                else:
                    head_message = 'Team Invitation Request'
                    body_message = f'Congratulations! Your invitation request was accepted by {existing_talent["first_name"]} {existing_talent["last_name"]} to join the team: {existing_team["name"]}.'
                await add_team_member(existing_talent['user_id'], existing_request['request_for']['team_id'], session, existing_request['request_for']['member_type'])

                if existing_request['request_for']['project_id'] and existing_request['request_for']['team_id'] and existing_request['request_for']['role']:
                    updated_workers = []
                    existing_bid = await core_service.read_one(
                        Collections.BIDS, {'project_id': existing_request['request_for']['project_id'], 'bid_by.entity_id': existing_request['request_for']['team_id'], 'is_deleted': False}
                    )
                    if not existing_bid:
                        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_BID_NOT_FOUND)

                    existing_project = await check_project(existing_bid['project_id'])

                    for worker in existing_bid['workers']:
                        if worker['role'] == existing_request['request_for']['role']:
                            if worker['user_id'] and worker['accepted_date']:
                                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Role has been already accepted!')
                            worker['user_id'] = existing_talent['user_id']
                            worker['first_name'] = existing_talent['first_name']
                            worker['last_name'] = existing_talent['last_name']
                            worker['accepted_date'] = current_date_in_epochs

                        updated_workers.append(worker)

                    # Update the bid with the new worker.
                    existing_bid = await core_service.update_one(Collections.BIDS, data_filter={'_id': existing_bid['_id']}, update={'$set': {'workers': updated_workers}}, session=session)

                    # Update the milestones as well.
                    existing_milestones = await core_service.read_many(Collections.MILESTONES, data_filter={'bid_id': existing_bid['_id'], 'is_deleted': False})
                    if existing_milestones:
                        for milestone in existing_milestones:
                            milestone_workers = []
                            for worker in milestone['workers']:
                                if worker['role'] == existing_request['request_for']['role']:
                                    worker['user_id'] = existing_talent['user_id']
                                    worker['first_name'] = existing_talent['first_name']
                                    worker['last_name'] = existing_talent['last_name']
                                    worker['accepted_date'] = current_date_in_epochs
                                milestone_workers.append(worker)
                            milestone['workers'] = milestone_workers
                            await core_service.update_one(Collections.MILESTONES, data_filter={'_id': milestone['_id']}, update={'$set': {'workers': milestone_workers}}, session=session)

                    # @todo The contract notification should also be sent to the new worker, if the contract is initiated by the client.
                    signatures = []
                    existing_documents = await core_service.read_many(
                        Collections.PROJECT_DOCUMENTS,
                        data_filter={'project_id': existing_request['request_for']['project_id'], 'bid_id': existing_bid['_id'], 'status': enums.DocumentStatus.ACTIVE.value, 'is_deleted': False},
                    )
                    if existing_documents:
                        for existing_document in existing_documents:
                            for worker in existing_document['signatures']:
                                if worker['role'] == existing_request['request_for']['role']:
                                    if worker['user_id'] and worker['accepted_date']:
                                        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Document has already been signed!')
                                    worker['user_id'] = existing_talent['user_id']
                                    worker['first_name'] = existing_talent['first_name']
                                    worker['last_name'] = existing_talent['last_name']
                                    worker['accepted_date'] = current_date_in_epochs
                                signatures.append(worker)
                            await core_service.update_one(Collections.PROJECT_DOCUMENTS, data_filter={'_id': existing_document['_id']}, update={'$set': {'signatures': signatures}}, session=session)

                    head_message = 'Project Team Invitation Request'
                    body_message = (
                        f'Congratulations! Your invitation was accepted by {existing_talent["first_name"]} {existing_talent["last_name"]} to join the project: {existing_project["details"]["name"]}.'
                    )

                await core_service.update_many(
                    Collections.REQUESTS,
                    data_filter={
                        '_id': {'$ne': existing_request['_id']},
                        'request_to.user_id': existing_request['request_to']['user_id'],
                        'request_from.team_id': existing_request['request_from']['team_id'],
                        'request_for.project_id': existing_request['request_for']['project_id'],
                        'request_for.role': existing_request['request_for']['role'],
                        'is_deleted': False,
                    },
                    update={'$set': {'request_status': enums.RequestStatus.INACTIVE.value}},
                    session=session,
                )

            # Change the request status to ACCEPTED.
            updated_request = await core_service.update_one(
                Collections.REQUESTS, data_filter={'_id': existing_request['_id']}, update={'$set': {'request_status': enums.RequestStatus.ACCEPTED.value, 'has_visited': True}}, session=session
            )

            if updated_request:
                request_link = f'{updated_request["redirect_url"]}'
                template_body = await template_util.get_template('app/server/templates/requests.html', head_message=head_message, body_message=body_message, request_link=request_link)
                updated_request['switch_team_id'] = updated_request['request_from']['team_id']
                custom_payload: dict[str, Any] = {
                    'request_id': updated_request['_id'],
                    'request_status': updated_request['request_status'],
                    'request_type': updated_request['request_type'],
                    'user_status': updated_request['user_status'],
                    'head_message': updated_request['head_message'],
                    'request_from': updated_request['request_from'],
                    'request_to': updated_request['request_to'],
                    'request_for': updated_request['request_for'],
                    'switch_team_id': updated_request['request_to']['team_id'],
                    'team_id': updated_request['request_to']['team_id'],
                }
                asyncio.create_task(send_email(recipients=[from_user['email']], subject=head_message, body=template_body, is_html=True))
                asyncio.create_task(
                    send_notifications(
                        title=head_message,
                        message=body_message,
                        topics=[updated_request['request_from']['user_id']],
                        custom_payload={'priority': enums.NotificationPriority.PRIORITY_2.value, **custom_payload},
                    )
                )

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

    if team_id:
        await check_team(team_id)
        await check_team_member(team_id, existing_talent['user_id'])

    existing_request = await core_service.read_one(Collections.REQUESTS, {'_id': request_id, 'is_deleted': False})
    if not existing_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_REQUEST_NOT_FOUND)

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

    # The team member is rejecting the request for the talent to join. JOIN REQUEST ACCEPTANCE
    if team_id:
        existing_team = await check_team(team_id)
        head_message = 'Team Join Request'
        body_message = f'Unfortunately! Your request to join the team: {existing_team["name"]} was rejected by one of the members.'

    # The single talent is accepting the request to join the team or team and project. INVITATION REQUEST ACCEPTANCE
    elif existing_request['request_for']['team_id']:
        existing_team = await check_team(existing_request['request_for']['team_id'])
        head_message = 'Team Invitation Request'
        body_message = f'Unfortunately! Your invitation request was rejected by {existing_talent["first_name"]} {existing_talent["last_name"]} to join the team: {existing_team["name"]}.'

        if existing_request['request_for']['project_id'] and existing_request['request_for']['team_id'] and existing_request['request_for']['role']:
            existing_project = await check_project(existing_request['request_for']['project_id'])
            head_message = 'Project Team Invitation Request'
            body_message = f'Congratulations! Your invitation was accepted by {existing_talent["first_name"]} {existing_talent["last_name"]} \
                            to join the project: {existing_project["details"]["name"]} for the role: {existing_request["request_for"]["role"]}.'

    # Change the request status to REJECTED.
    updated_request = await core_service.update_one(
        Collections.REQUESTS, data_filter={'_id': existing_request['_id']}, update={'$set': {'request_status': enums.RequestStatus.REJECTED.value, 'has_visited': True}}
    )

    if updated_request:
        request_link = f'{updated_request["redirect_url"]}'
        template_body = await template_util.get_template('app/server/templates/requests.html', head_message=head_message, body_message=body_message, request_link=request_link)
        updated_request['switch_team_id'] = updated_request['request_from']['team_id']
        custom_payload: dict[str, Any] = {
            'request_id': updated_request['_id'],
            'request_status': updated_request['request_status'],
            'request_type': updated_request['request_type'],
            'user_status': updated_request['user_status'],
            'head_message': updated_request['head_message'],
            'request_from': updated_request['request_from'],
            'request_to': updated_request['request_to'],
            'request_for': updated_request['request_for'],
            'switch_team_id': updated_request['request_to']['team_id'],
            'team_id': updated_request['request_to']['team_id'],
        }
        asyncio.create_task(send_email(recipients=[from_user['email']], subject=head_message, body=template_body, is_html=True))
        asyncio.create_task(
            send_notifications(
                title=head_message,
                message=body_message,
                topics=[updated_request['request_from']['user_id']],
                custom_payload={'priority': enums.NotificationPriority.PRIORITY_2.value, **custom_payload},
            )
        )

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

    return decoded_data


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
        data['request_from'] = {
            'user_id': request_from['user_id'],
            'first_name': request_from['first_name'],
            'last_name': request_from['last_name'],
            'image_uri': request_from['image_uri'],
            'role': request_from['title'] + ' of ' + request_from['company_name'],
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

    for user_id in params.requests_to.user_ids:
        request_payload = CreateRequestDB(
            head_message=head_message,
            body_message=body_message,
            message=params.message,
            redirect_url=params.redirect_url,
            request_from=request_from.dict(),
            request_to=RequestTo(user_id=user_id).dict(),
            request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id, role=params.request_for.role, member_type=params.request_for.member_type).dict(),
            request_status=request_status,
        ).dict()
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

    for team_id in params.requests_to.team_ids:
        is_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'user_id': request_from.user_id, 'is_deleted': False})
        if not is_team_member:
            existing_team_members = await core_service.read_many(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'is_deleted': False})
            requests_payload = [
                CreateRequestDB(
                    head_message=head_message,
                    body_message=body_message,
                    message=params.message,
                    redirect_url=params.redirect_url,
                    request_from=request_from.dict(),
                    request_to=RequestTo(user_id=existing_team_member['user_id'], team_id=existing_team_member['team_id']).dict(),
                    request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id).dict(),
                    request_type=enums.RequestType.JOIN.value if request_from.entity == enums.Entity.TALENT.value else enums.RequestType.INVITATION.value,
                    request_status=request_status,
                ).dict()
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

    for email_id in params.requests_to.email_ids:
        request_payload = CreateRequestDB(
            head_message=head_message,
            body_message=body_message,
            message=params.message,
            redirect_url=params.redirect_url,
            request_from=request_from.dict(),
            request_to=RequestTo(email_id=email_id).dict(),
            request_for=RequestFor(team_id=params.request_for.team_id, project_id=params.request_for.project_id, role=params.request_for.role, member_type=params.request_for.member_type).dict(),
            user_status=enums.UserStatus.UNREGISTERED.value,
            request_status=request_status,
        ).dict()
        registered_user = await core_service.read_one(Collections.USERS, data_filter={'email': email_id, 'checkpoint': enums.Checkpoint.COMPLETE.value, 'is_deleted': False})
        if registered_user:
            request_payload['request_to']['user_id'] = registered_user['_id']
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

    # create team member
    team_member = {'user_id': user_id, 'team_id': team_id, 'member_type': member_type}

    existing_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'user_id': user_id, 'team_id': team_id, 'is_deleted': False})
    if existing_team_member:
        return

    await core_service.create_one(Collections.TEAM_MEMBERS, data=team_member, session=session)


REQUEST_PROJECTION = {'send_to': {'first_name': 1, 'last_name': 1, 'image_uri': 1, 'role': 1, 'rating': 1, 'user_id': 1}, 'created_at': 1, 'status': '$request_status', 'request_for': {'role': 1}}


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
