from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models import team_info as team_models
from app.server.services import talent_onboarding, team
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.static.enums import TeamMeberStatusChanges, TeamMemberStatus, TeamMemberStatusAccess


async def get_team_member(user_id: str, team_id: str, custom_exception: str = None, raise_exception=True):
    team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'user_id': user_id})
    if raise_exception:
        if not team_member:
            exception = custom_exception if custom_exception else localization.EXCEPTION_TEAM_MEMBER_NOT_FOUND
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exception)
    return team_member


async def invite_team_member(invite_request, _token):
    print(invite_request, _token)
    # create request_token
    # generate link
    # create invite object
    # insert invitation document
    # send email with the given variables
    return {}


async def add_team_member(add_request, _token):
    # validate talent
    await talent_onboarding.get_talent(add_request.user_id)

    # validate team
    await team.get_team(add_request.team_id)

    # validate if user trying to invite is a team member
    await get_team_member(user_id=_token['created'], team_id=add_request.team_id, custom_exception=localization.EXCEPTION_ONLY_TEAM_MEMBER_ACCESS)

    # check if team member already exists
    team_member_exists = await get_team_member(user_id=_token['created'], team_id=add_request.team_id)

    if team_member_exists and team_member_exists['status'] == TeamMemberStatus.ACCEPTED:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_INVITED)

    team_member_obj = {'user_id': add_request.user_id, 'team_id': add_request.team_id, 'created_by': _token['user_id'], 'updated_by': _token['user_id']}

    team_member_obj = team_models.TeamMemberDB(**team_member_obj).dict(exclude_none=True)
    team_member_obj = await core_service.update_one(Collections.TEAM_MEMBERS, data_filter={'team_id': add_request.team_id, 'user_id': add_request.user_id}, update=team_member_obj, upsert=True)
    # TODO - send email
    # get invite link
    # send email

    return team_member_obj


async def validate_access_to_change_status(to_check_id, team_member):
    change_not_allowed = HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_STATUS_CHANGE_NOT_ALLOWED)

    allowed = True

    access_list = TeamMemberStatusAccess.get_access_list(team_member['status'])
    if 'user_id' in access_list:
        if to_check_id != team_member['user_id']:
            allowed = False

    if 'team_id' in access_list:
        is_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_member['team_id'], 'user_id': to_check_id, 'status': TeamMemberStatus.ACCEPTED})
        if not is_team_member:
            allowed = False
        else:
            allowed = True

    if not allowed:
        raise change_not_allowed


async def update_member(update_team_member: team_models.TeamMemberUpdateRequest, _token):
    # validate that talent exists
    await talent_onboarding.get_talent(update_team_member.user_id)

    # validate that team exists
    await team.get_team(update_team_member.team_id)

    team_member = get_team_member(user_id=update_team_member.user_id, team_id=update_team_member.team_id)

    # validate that the user has access to change this status
    await validate_access_to_change_status(_token['user_id'], team_member)

    # validate change in status
    TeamMeberStatusChanges.validate_change(team_member['status'], update_team_member.status)

    update_team_member = await core_service.update_one(
        Collections.TEAM_MEMBERS,
        data_filter={'talend_id': update_team_member.user_id, 'team_id': update_team_member.team_id},
        update={'$set': {'status': update_team_member.status, 'updated_by': _token['user_id']}},
    )
    return update_team_member


async def get_all_teams_members_paginated(page, page_size, search_query):
    print(page, page_size, search_query)
    return {}
