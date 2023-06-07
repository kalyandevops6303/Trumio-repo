from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.talent_info import TalentInfoCreateDB, TalentInfoCreateRequest, TalentInfoUpdateDB, TalentInfoUpdateOnboardingDB, TalentInfoUpdateRequest
from app.server.models.users import UserUpdateDB
from app.server.models.users_availability import UsersAvailabilityCreateDB, UsersAvailabilityUpdateDB
from app.server.static import constants, enums, localization
from app.server.static.collections import Collections


async def create_talent_account(params: TalentInfoCreateRequest, token=dict[str, Any]) -> dict[str, Any]:
    """
    Creates a talent account details for a user.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account creation parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the created talent information.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    talent_data = params.dict(exclude_none=True)
    talent_data['user_id'] = token['user_id']
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_ID_TOKEN_INVALID)
    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': token['user_id']})
    if talent_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_TALENT_EXISTS)
    user_update = UserUpdateDB(checkpoint=enums.Checkpoint.PROFILE_DETAILS).dict(exclude_none=True)
    talent_info = TalentInfoCreateDB(**talent_data)
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            talent_info = await core_service.create_one(Collections.TALENT_INFO, talent_info)
            user_update = await core_service.update_one(Collections.USERS, user_details['_id'], update={'$set': user_update})
    return talent_info


async def update_talent_profile_details(params: TalentInfoUpdateRequest, token=dict[str, Any]) -> dict[str, Any]:
    """
    Updates a talent profile details.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account update parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the updated talent profile details.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    talent_data = params.dict(exclude_none=True)
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': token['user_id']})
    if not talent_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    change_availability = False
    if params.availability:
        change_availability = True
        availability_exists = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': token['user_id']})
        if availability_exists:
            availability_data = UsersAvailabilityUpdateDB(**talent_data['availability']).dict(exclude_none=True)
            avail = (False, availability_data)  # False means create is false i.e. we need to update on the database
        else:
            availability_data = UsersAvailabilityCreateDB(user_id=token['user_id'], **talent_data['availability']).dict(exclude_none=True)
            avail = (True, availability_data)  # True means create is true i.e. we need to create on the database
        del talent_data['availability']
    talent_update = (
        TalentInfoUpdateDB(**talent_data).dict(exclude_none=True) if user_details['checkpoint'] == enums.Checkpoint.COMPLETE else TalentInfoUpdateOnboardingDB(**talent_data).dict(exclude_none=True)
    )
    if user_details['checkpoint'] != enums.Checkpoint.COMPLETE and not params.availability:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_ONBOARDING_NOT_FOUND)

    # NOTE: this checkpoint needs to be set for for Payment details
    user_update = UserUpdateDB(checkpoint=enums.Checkpoint.COMPLETE).dict(exclude_none=True) if user_details['checkpoint'] != enums.Checkpoint.COMPLETE else False

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            talent_update = await core_service.update_one(Collections.TALENT_INFO, talent_exists['_id'], update={'$set': talent_update})
            if user_update:
                user_update = await core_service.update_one(Collections.USERS, user_details['_id'], update={'$set': user_update})
            if change_availability:
                (crate_availibility, availability_data) = avail
                if crate_availibility:
                    await core_service.create_one(Collections.USER_AVAILABILITY, availability_data)
                else:
                    await core_service.update_one(Collections.USER_AVAILABILITY, availability_exists['_id'], update={'$set': availability_data})
    return talent_data


async def get_user_details(user_id: str, user_type: enums.Role) -> dict[str, Any]:

    aggregate_query: list[dict[str, Any]] = []
    if user_type == enums.Role.TALENT:
        aggregate_query = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': Collections.TALENT_INFO, 'localField': '_id', 'foreignField': 'user_id', 'as': 'talent_info'}},
            {'$unwind': {'path': '$talent_info', 'preserveNullAndEmptyArrays': False}},
            {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': '_id', 'foreignField': 'user_id', 'as': 'availability'}},
            {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': False}},
            {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_code', 'foreignField': 'dial_code', 'as': 'phone_country'}},
            {'$unwind': {'path': '$phone_country', 'preserveNullAndEmptyArrays': False}},
            {'$project': constants.TALENT_FIELDS},
        ]
    else:
        aggregate_query = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': '_id', 'foreignField': 'user_id', 'as': 'client_info'}},
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': False}},
            {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': '_id', 'foreignField': 'user_id', 'as': 'availability'}},
            {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': False}},
            {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_code', 'foreignField': 'dial_code', 'as': 'phone_country'}},
            {'$unwind': {'path': '$phone_country', 'preserveNullAndEmptyArrays': False}},
            {'$project': constants.CLIENT_FIELDS},
        ]
    return await core_service.query_read(Collections.USERS, aggregate_query)
