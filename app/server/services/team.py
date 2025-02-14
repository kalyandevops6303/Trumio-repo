from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models import team_info as team_models
from app.server.models.custom_types import EmailStr
from app.server.services import talent_onboarding, team_member, validators_helper
from app.server.services.validations import check_talent, check_team
from app.server.static import constants, enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, otp_utils
from app.server.vendor import storage
from app.server.vendor.notification.master import Notification


async def create_team(params: team_models.TeamInfoCreateRequest, _token: dict[str, Any], team_id: Optional[str] = None) -> dict[str, Any]:
    """
    Create a team with the given parameters.

    Args:
        params (team_models.TeamInfoCreateRequest): The parameters for creating the team.
        _token (dict[str, Any]): The user token.

    Returns:
        dict[str, Any]: The created team data.
    """

    if team_id:
        existing_team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': team_id, 'creation_status': {'$in': [enums.TeamCreationStatus.DRAFT]}, 'is_deleted': False})
        if not existing_team:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)

    # Convert params to a dictionary
    params_dict: dict[str, Any] = params.model_dump(exclude_none=True)
    # @note Currently check is not needed.
    # await validations.check_user_profile(_token['user_id'], _token['user_type'])
    # Verify and generate download URL for team logo if it exists
    if params_dict.get('team_logo'):
        logo_uri: str = params_dict.get('team_logo')
        await storage.verify_blob(logo_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        team_logo = await storage.generate_download_url(logo_uri, False)
        params_dict['team_logo'] = team_logo
        # params_dict['team_logo'] = team_logo.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)

    # Validate and set the team member type based on the team type
    if params.team_type == enums.TeamType.CLUB:
        await validators_helper.validate_club_request(params_dict)
        creater_team_member = enums.TeamMemberType.ADMIN
    else:
        await validators_helper.validate_team_request(params_dict)
        creater_team_member = enums.TeamMemberType.MEMBER

    # Validate model metadata and get talent information
    await validators_helper.validate_model_metadata(params_dict)
    await validators_helper.check_team_name(params.team_type.value, params.name, params.education_institute)
    existing_talent = await talent_onboarding.get_talent(_token['user_id'], validate_only=False)

    # Set the created_by field to the user ID
    params_dict['created_by'] = _token['user_id']

    # Create the team in the database based on the team type
    if params.team_type == enums.TeamType.TEAM:
        team_data = team_models.TeamInfoCreateDB(**params_dict).model_dump(exclude_none=True)
    else:
        await verify_email_otp(str(params.email), str(params.email_code))
        del params_dict['email_code']
        team_data = team_models.ClubInfoCreateDB(**params_dict).model_dump(exclude_none=True)

    if team_id:
        team = await core_service.update_one(collection_name=Collections.TEAM_INFO, data_filter={'_id': team_id}, update={'$set': team_data})
    else:
        team = await core_service.create_one(Collections.TEAM_INFO, data=team_data)

    await send_team_notification(existing_talent, team, _token)

    # Add creator as a team member if team is not already created as part of a draft
    if not team_id:
        await team_member.add_team_member(_token['user_id'], team['_id'], creater_team_member)

    # Query the team details with member information
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'_id': team['_id']}},
        {'$lookup': {'from': Collections.SKILLS, 'localField': 'skills', 'foreignField': '_id', 'as': 'skills'}},
        {'$lookup': {'from': Collections.TOOLS, 'localField': 'tools', 'foreignField': '_id', 'as': 'tools'}},
        {'$lookup': {'from': Collections.TEAM_MEMBERS, 'localField': '_id', 'foreignField': 'team_id', 'as': 'team_members'}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'team_members.user_id', 'foreignField': 'user_id', 'as': 'team_members'}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'created_by', 'foreignField': 'user_id', 'as': 'created_by'}},
        {'$unwind': {'path': '$created_by', 'preserveNullAndEmptyArrays': True}},
        {'$project': constants.TEAM_DETAILS_PROJECTION_WITH_MEMBERS},
    ]
    team_data = await core_service.query_read(Collections.TEAM_INFO, aggregate_query)

    return team_data[0]


async def update_team(params: team_models.TeamInfoUpdateRequest, _token: dict[str, Any]) -> dict[str, Any]:
    """
    Update team information.

    Args:
        params (team_models.TeamInfoUpdateRequest): The updated team information.
        _token (dict[str, Any]): The user token.

    Returns:
        dict[str, Any]: The updated team information.

    """
    params_dict: dict[str, Any] = params.model_dump(exclude_none=True, by_alias=True)
    team_id = params_dict['_id']
    del params_dict['_id']

    if 'team_logo' in params_dict:
        params_dict['team_logo'] = params_dict['team_logo']

    if params_dict.get('team_logo'):
        logo_uri: str = params_dict.get('team_logo')
        await storage.verify_blob(logo_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        team_logo = await storage.generate_download_url(logo_uri, False)
        params_dict['team_logo'] = team_logo
        # params_dict['team_logo'] = team_logo.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)

    await validators_helper.validate_model_metadata(params_dict)
    team_details = await get_team(team_id)

    # validate team/club name
    if params.name:
        education_institute = team_details.get('education_institute') if team_details['team_type'] == enums.TeamType.CLUB else None
        await validators_helper.check_team_name(team_details['team_type'], params.name, education_institute)

    if team_details['team_type'] == enums.TeamType.CLUB:
        if team_details['club_status'] != enums.ClubStatus.ACCEPTED:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_CLUB_NOT_APPROVED)
        update = team_models.ClubInfoUpdateDB(**params_dict).model_dump(exclude_none=True)
    else:
        update = team_models.TeamInfoUpdateDB(**params_dict).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.TEAM_INFO, data_filter={'_id': team_id}, update={'$set': update})


async def delete_draft_team(team_id: str, token: dict[str, Any]):
    existing_team = await check_team(team_id)
    if token['user_id'] != existing_team['created_by']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_USER_TEAM_DRAFT_DELETE_INVALID_ACCESS)

    if existing_team['creation_status'] != enums.TeamCreationStatus.DRAFT:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='The team is not in draft status')

    await core_service.delete_one(collection_name=Collections.TEAM_INFO, data_filter={'_id': team_id})
    return 'The team draft has been deleted'


async def check_draft_team(token: dict[str, Any], team_type: str = None):
    """
    Check if there is any draft team for the user.
    """

    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'created_by': token['user_id'], 'creation_status': enums.TeamCreationStatus.DRAFT.value, 'is_deleted': False}},
        {'$lookup': {'from': Collections.SKILLS, 'localField': 'skills', 'foreignField': '_id', 'as': 'skills'}},
        {'$lookup': {'from': Collections.TOOLS, 'localField': 'tools', 'foreignField': '_id', 'as': 'tools'}},
        {'$lookup': {'from': Collections.PROJECT_AREA, 'localField': 'interests', 'foreignField': '_id', 'as': 'interests'}},
        {'$lookup': {'from': Collections.SERVICES, 'localField': 'services', 'foreignField': '_id', 'as': 'services'}},
        {'$lookup': {'from': Collections.LANGUAGES, 'localField': 'languages_supported', 'foreignField': '_id', 'as': 'languages_supported'}},
        {'$lookup': {'from': Collections.EDUCATION_INSTITUTES, 'localField': 'education_institute', 'foreignField': '_id', 'as': 'education_institute'}},
        {'$lookup': {'from': Collections.TEAM_MEMBERS, 'localField': '_id', 'foreignField': 'team_id', 'as': 'team_members'}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'team_members.user_id', 'foreignField': 'user_id', 'as': 'team_members'}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'created_by', 'foreignField': 'user_id', 'as': 'created_by'}},
        {'$unwind': {'path': '$created_by', 'preserveNullAndEmptyArrays': True}},
        {'$project': constants.TEAM_DETAILS_PROJECTION_WITH_MEMBERS},
    ]
    if team_type:
        aggregate_query.append({'$match': {'team_type': team_type}})
    team_data = await core_service.query_read(Collections.TEAM_INFO, aggregate_query)

    if team_data:
        return {'has_draft_team': True, 'data': team_data[0]}

    return {'has_draft_team': False, 'data': None}


async def save_draft_team(request: team_models.TeamInfoDraftCreateRequest, _token: dict[str, Any], team_id: Optional[str] = None):
    """
    Save draft team.
    """
    if team_id:
        existing_team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': team_id, 'creation_status': {'$in': [enums.TeamCreationStatus.DRAFT]}, 'is_deleted': False})
        if not existing_team:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)

    params_dict: dict[str, Any] = request.model_dump(exclude_none=True)

    if params_dict.get('team_logo'):
        logo_uri: str = params_dict.get('team_logo')
        await storage.verify_blob(logo_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        team_logo = await storage.generate_download_url(logo_uri, False)
        params_dict['team_logo'] = team_logo

    params_dict['creation_status'] = enums.TeamCreationStatus.DRAFT.value

    # Set the team member type based on the team type
    if request.team_type == enums.TeamType.CLUB:
        creater_team_member = enums.TeamMemberType.ADMIN
    else:
        creater_team_member = enums.TeamMemberType.MEMBER

    # Validate model metadata
    await validators_helper.validate_model_metadata(params_dict)

    await validators_helper.check_team_name(request.team_type.value, request.name, request.education_institute)

    # Set the created_by field to the user ID
    params_dict['created_by'] = _token['user_id']

    # Create the team in the database based on the team type
    if request.team_type == enums.TeamType.TEAM:
        team_data = team_models.TeamInfoCreateDraftDB(**params_dict).model_dump()
    else:
        team_data = team_models.ClubInfoCreateDraftDB(**params_dict).model_dump()

    if team_id:
        team = await core_service.update_one(collection_name=Collections.TEAM_INFO, data_filter={'_id': team_id}, update={'$set': team_data})
    else:
        team = await core_service.create_one(Collections.TEAM_INFO, data=team_data)

    # Add creator as a team member if team is not already created as part of a draft
    if not team_id:
        await team_member.add_team_member(_token['user_id'], team['_id'], creater_team_member)

    return {'message': f"The team draft '{team['name']}' has been created!", 'team_id': team['_id']}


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


async def get_all_teams_paginated(page: int, page_size: int, search_query: Optional[str]) -> dict[str, Any]:
    """
    Retrieves all teams in a paginated manner based on the specified parameters.

    Parameters:
        page (int): The page number to retrieve.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the teams by name.

    Returns:
        dict[str, Any]: A dictionary containing the paginated team data.
    """
    aggregate = []
    if search_query:
        search_filter = {'$match': {'name': {'$regex': search_query, '$options': 'i'}}}
        aggregate = [search_filter]
    data = await core_service.query_read(Collections.TEAM_INFO, aggregate=aggregate, page=page, page_size=page_size, paging_data=True)

    return data


async def get_teams_by_talent(talent_id: str, page: int, page_size: int, search_query: Optional[str]) -> dict[str, Any]:
    """
    Retrieves all teams in a paginated manner based on the specified parameters.

    Parameters:
        page (int): The page number to retrieve.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the teams by name.
        talent_id (str): The ID of the talent.
    Returns:
        dict[str, Any]: A dictionary containing the paginated team data.
    """
    pipelines: list[dict[str, Any]] = []
    if search_query:
        search_filter = {'$match': {'name': {'$regex': search_query, '$options': 'i'}}}
        pipelines.append(search_filter)

    filter_dict = {'$match': {'user_id': talent_id}}

    team_details_lookup = {'$lookup': {'from': 'team_info', 'let': {'team_id': '$team_id'}, 'pipeline': [{'$match': {'$expr': {'$eq': ['$_id', '$$team_id']}}}], 'as': 'team_details'}}

    unwind_team_details = {'$unwind': '$team_details'}
    replace_root_stage = {'$replaceRoot': {'newRoot': '$team_details'}}

    pipelines.extend([filter_dict, team_details_lookup, unwind_team_details, replace_root_stage])

    data = await core_service.query_read(Collections.TEAM_MEMBERS, aggregate=pipelines, page=page, page_size=page_size, paging_data=True)

    return data


async def delete_team(team_id: str):
    """
    Deletes a team with the given team ID.

    Args:
        team_id (str): The ID of the team to be deleted.

    Returns:
        None
    """
    # TODO - who can delete? - functionality not in this milestone
    await get_team(team_id, validate_only=True)
    await core_service.update_one(Collections.TEAM_INFO, data_filter={'_id': team_id}, update={'$set': {'is_deleted': True}})


async def create_email_otp(email: EmailStr, token: dict[str, Any]):
    """
    Creates a new OTP for email verification.

    Args:
        email (str): The email address to create an OTP for.

    Returns:
        None
    """
    # Email should not already exist.
    existing_email_user = await core_service.read_one(Collections.USERS, data_filter={'email': email})
    existing_email_club = await core_service.read_one(Collections.TEAM_INFO, data_filter={'email': email})
    if existing_email_user or existing_email_club:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EMAIL_EXISTS)

    existing_talent = await check_talent(token['user_id'])
    sender_name = existing_talent['first_name'] + ' ' + existing_talent['last_name']
    sender_image = existing_talent['image_uri']
    sender_type = token['user_type']

    # Invalidate previously generated OTP, if found.
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email, 'is_used': False})
    if existing_otp:
        existing_otp['is_used'] = True
        await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})

    # Generate the new OTP.
    (otp, otp_expiry) = otp_utils.generate_otp(timedelta(minutes=5))
    otp_data = {'email': email, 'code': otp, 'is_used': False, 'expiry': otp_expiry, 'user_type': enums.TeamType.CLUB}

    # Save the new OTP to the database.
    await core_service.create_one(Collections.EMAIL_OTP_COLLECTION, otp_data)

    notification = Notification(
        notification_type='CLUB_CREATION_INITIATED', to_entity_emails=[email], metadata={'otp': otp, 'sender_name': sender_name, 'sender_image': sender_image, 'sender_type': sender_type}
    )
    notification.send_background_notifications()

    return f'OTP sent to {email}.'


async def verify_email_otp(email: str, email_code: str):
    # Check if the OTP is valid.
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': email, 'user_type': enums.TeamType.CLUB, 'is_used': False})
    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)
    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)
    if email_code != existing_otp['code']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    if date_utils.has_expired(existing_otp['expiry']):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)
    # Invalidate the current OTP.
    existing_otp['is_used'] = True
    await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})


async def send_team_notification(talent: Optional[dict[str, Any]], team: dict[str, Any], token: dict[str, Any]):
    custom_payload = {}
    sender_name = talent['first_name'] + ' ' + talent['last_name'] if talent else ''
    sender_image = talent['image_uri'] if talent else ''
    sender_type = enums.Entities.TALENT.value
    entity = enums.TeamType.TEAM.value

    if team['team_type'] == enums.TeamType.CLUB:
        entity = enums.TeamType.CLUB.value

    custom_payload = {
        'group_name': team['name'],
        'group_logo': team['team_logo'],
        'group_type': team['team_type'],
        'switch_team_id': team['_id'],
        'entity': entity,
        'sender_name': sender_name,
        'sender_image': sender_image,
        'sender_type': sender_type,
    }
    if team['team_type'] == enums.TeamType.CLUB:
        notification = Notification(notification_type='CLUB_CREATED_PENDING_APPROVAL', from_entity_id=token['user_id'], to_entity_ids=[token['user_id']], metadata={**custom_payload})
    elif team['team_type'] == enums.TeamType.TEAM:
        notification = Notification(notification_type='TEAM_CREATED', from_entity_id=token['user_id'], to_entity_ids=[token['user_id']], metadata={**custom_payload})
    notification.send_background_notifications()
