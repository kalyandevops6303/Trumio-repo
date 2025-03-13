from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
import app.server.services.comet_chat as comet_chat_service
from app.server.models.client_info import ClientInfoCreateDB, ClientInfoCreateRequest, ClientInfoUpdateDB, ClientInfoUpdateRequest
from app.server.models.users import UserUpdateDB
from app.server.models.users_availability import UsersAvailabilityCreateDB, UsersAvailabilityUpdateDB
from app.server.services import validators_helper
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.vendor import storage


async def create_client_account(params: ClientInfoCreateRequest, token: dict[str, Any]) -> dict[str, Any]:
    """
    Creates a client account details for a user.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account creation parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the success message.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    user_id = token['user_id']
    input_data = params.model_dump(exclude_none=True)
    client = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    delegate_aggregate_query = [
        {'$match': {'invitee.user_id': token['user_id'], 'user_status': enums.UserStatus.REGISTERED.value}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'foreignField': 'user_id', 'localField': 'invited_by.user_id', 'as': 'client_details'}},
        {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
    ]

    delegate_invitation = await core_service.query_read(Collections.DELEGATE_INVITATIONS, delegate_aggregate_query)
    delegate_invitation = delegate_invitation[0] if delegate_invitation else None
    new_checkpoint = enums.Checkpoint.COMPLETE if delegate_invitation else enums.Checkpoint.PROFILE_DETAILS
    user_update = UserUpdateDB(checkpoint=new_checkpoint).model_dump(exclude_none=True)
    is_update = False
    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        image_uri = await storage.generate_download_url(params.image_uri, False)
        input_data['image_uri'] = image_uri
        # input_data['image_uri'] = image_uri.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)

    if client:
        client_to_create = ClientInfoUpdateDB(**input_data).model_dump(exclude_none=True)
    else:
        input_data['user_id'] = user_id
        client_to_create = (
            ClientInfoCreateDB(**input_data, is_org_admin=False, org_slug_id=delegate_invitation.get('client_details', {}).get('org_slug_id')).model_dump()
            if delegate_invitation
            else ClientInfoCreateDB(**input_data).model_dump()
        )
        is_update = True

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            client_to_create = await core_service.update_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id}, update={'$set': client_to_create}, upsert=True, session=session)
            if is_update:
                await core_service.update_one(Collections.USERS, user_id, update={'$set': user_update}, session=session)
    chat_response = await comet_chat_service.create_user(token)
    if not chat_response.get('error'):
        comet_chat_token = chat_response['data']['authToken']
        return {'message': 'Talent account created successfully', 'comet_chat_token': comet_chat_token}
    return {'message': 'Client account created successfully'}


async def update_client_profile_details(params: ClientInfoUpdateRequest, token: dict[str, Any]) -> dict[str, Any]:
    """
    Updates a client profile details.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account update parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the success message.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    input_data = params.model_dump(exclude_none=True)
    user_id = token['user_id']

    client_exists = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    if not client_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)

    # await check_all_ids(params)
    await validators_helper.validate_model_metadata(params_dict=input_data)

    if 'company_logo' in params:
        input_data['company_logo'] = params.company_logo

    if 'image_uri' in params:
        input_data['image_uri'] = params.image_uri

    if params.company_logo:
        await storage.verify_blob(params.company_logo, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        company_logo = await storage.generate_download_url(params.company_logo, False)
        input_data['company_logo'] = company_logo
        # input_data['company_logo'] = company_logo.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)

    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        image_uri = await storage.generate_download_url(params.image_uri, False)
        input_data['image_uri'] = image_uri
        # input_data['image_uri'] = image_uri.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)

    change_availability = False
    if params.availability:
        # if not params.availability.weekdays_avl and not params.availability.weekends_avl:
        #     raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_AVAILABILITY_DATA)

        change_availability = True
        availability_exists = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id})
        if availability_exists:
            availability_data = UsersAvailabilityUpdateDB(**input_data['availability']).model_dump(exclude_none=True)
        else:
            availability_data = UsersAvailabilityCreateDB(user_id=user_id, **input_data['availability']).model_dump(exclude_none=True)
            availability_data['entity'] = enums.ProfileType.CLIENT
        del input_data['availability']

    client_update = ClientInfoUpdateDB(**input_data).model_dump(exclude_none=True)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            updated_client = await core_service.update_one(Collections.CLIENT_INFO, client_exists['_id'], update={'$set': client_update}, session=session)
            if change_availability:
                await core_service.update_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id}, update={'$set': availability_data}, session=session, upsert=True)

    if params.first_name or params.last_name or params.image_uri or params.company_tagline or params.title:
        await comet_chat_service.update_user(updated_client, token)
    return {'message': 'Client profile details updated successfully'}
