from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.client_info import ClientInfoCreateDB, ClientInfoCreateRequest, ClientInfoOnboardingDB, ClientInfoUpdateDB, ClientInfoUpdateRequest
from app.server.models.users import UserUpdateDB
from app.server.models.users_availability import UsersAvailabilityCreateDB, UsersAvailabilityUpdateDB
from app.server.static import enums, localization
from app.server.static.collections import Collections


async def create_client_account(params: ClientInfoCreateRequest, token=dict[str, Any]) -> dict[str, Any]:
    """
    Creates a client account details for a user.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account creation parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the created talent information.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    client_data = params.dict(exclude_none=True)
    client_data['user_id'] = token['user_id']
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_ID_TOKEN_INVALID)
    client_exists = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': token['user_id']})
    if client_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_CLIENT_EXISTS)
    user_update = UserUpdateDB(checkpoint=enums.Checkpoint.PROFILE_DETAILS).dict(exclude_none=True)
    client_info = ClientInfoCreateDB(**client_data, email=user_details['email'])
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            client_info = await core_service.create_one(Collections.CLIENT_INFO, client_info)
            user_update = await core_service.update_one(Collections.USERS, user_details['_id'], update={'$set': user_update})
    return client_info


async def update_client_profile_details(params: ClientInfoUpdateRequest, token=dict[str, Any]) -> dict[str, Any]:
    """
    Updates a client profile details.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account update parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the updated talent profile details.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    client_data = params.dict(exclude_none=True)
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id']})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    client_exists = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': token['user_id']})
    if not client_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)

    change_availability = False
    if params.availability:
        change_availability = True
        availability_exists = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': token['user_id']})
        if availability_exists:
            availability_data = UsersAvailabilityUpdateDB(**client_data['availability']).dict(exclude_none=True)
            avail = (False, availability_data)  # False means create is false i.e. we need to update on the database
        else:
            availability_data = UsersAvailabilityCreateDB(user_id=token['user_id'], **client_data['availability']).dict(exclude_none=True)
            avail = (True, availability_data)  # True means create is true i.e. we need to create on the database
        del client_data['availability']
    client_update = (
        ClientInfoUpdateDB(**client_data).dict(exclude_none=True) if user_details['checkpoint'] == enums.Checkpoint.COMPLETE else ClientInfoOnboardingDB(**client_data).dict(exclude_none=True)
    )
    if user_details['checkpoint'] != enums.Checkpoint.COMPLETE and not params.availability:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_ONBOARDING_NOT_FOUND)
    # NOTE: this checkpoint needs to be set for for Payment details
    user_update = UserUpdateDB(checkpoint=enums.Checkpoint.COMPLETE).dict(exclude_none=True) if user_details['checkpoint'] != enums.Checkpoint.COMPLETE else False

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            client_update = await core_service.update_one(Collections.CLIENT_INFO, client_exists['_id'], update={'$set': client_update})
            if user_update:
                user_update = await core_service.update_one(Collections.USERS, user_details['_id'], update={'$set': user_update})
            if change_availability:
                (crate_availibility, availability_data) = avail
                if crate_availibility:
                    await core_service.create_one(Collections.USER_AVAILABILITY, availability_data)
                else:
                    await core_service.update_one(Collections.USER_AVAILABILITY, availability_exists['_id'], update={'$set': availability_data})

    return client_data
