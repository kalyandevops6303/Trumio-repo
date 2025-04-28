from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
import app.server.services.comet_chat as comet_chat_service
from app.server.models.client_info import ClientInfoCreateDBV2, ClientInfoCreateRequest, ClientInfoUpdateDBV2, ClientInfoUpdateRequestV2, OrganisationUpdateDB
from app.server.models.talent_info import SocialLinks
from app.server.models.users import UserUpdateDBV2
from app.server.services import validators_helper
from app.server.static import constants, enums, localization
from app.server.static.collections import Collections
from app.server.vendor import storage


async def create_client_account(params: ClientInfoCreateRequest, token: dict[str, Any]) -> dict[str, Any]:
    """
    Creates a client account details for a user for flexternship.

    Args:
        params: An instance of ClientInfoCreateRequest containing the client account creation parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the success message.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a client account already exists for the user.
    """
    user_id = token['user_id']
    input_data = params.model_dump(exclude_none=True)

    # Format Input Data to transform linkedin url into social links
    if input_data.get('linkedin_url') is not None:
        input_data['social_links'] = [SocialLinks(platform=enums.DefaultSocialLinks.LINKEDIN, url=input_data['linkedin_url']).model_dump(exclude_none=True)]
        input_data.pop('linkedin_url')

    client = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})

    flextern_invitation = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.user_id': token['user_id'], 'user_status': enums.UserStatus.REGISTERED.value})
    if not flextern_invitation and not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Invitation for the client doesn\'t exist')

    existing_timezone = await core_service.read_one(Collections.TIMEZONES, data_filter={'name': input_data['timezone'], 'is_deleted': False})
    if not existing_timezone:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_TIMEZONE_NOT_FOUND)

    user_update = UserUpdateDBV2(checkpoint=enums.Checkpoint.COMPLETE, timezone=input_data.pop('timezone', None)).model_dump(exclude_none=True)

    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        image_uri = await storage.generate_download_url(params.image_uri, False)
        input_data['image_uri'] = image_uri

    if client:
        client_to_create = ClientInfoUpdateDBV2(**input_data).model_dump(exclude_none=True)
    else:
        input_data['user_id'] = user_id
        client_to_create = ClientInfoCreateDBV2(**input_data, org_slug_id=flextern_invitation['org_slug_id']).model_dump(exclude={'social_links'})

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id}, update={'$set': client_to_create}, upsert=True, session=session)
            await core_service.update_one(Collections.USERS, user_id, update={'$set': user_update}, session=session)

    return {'message': 'Client account created successfully'}


async def check_mandatory_client_onboarding_details(client_id: str, org_id: str) -> bool:
    client = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'_id': client_id})
    org = await core_service.read_one(Collections.ORGANIZATION, data_filter={'_id': org_id})
    client_check = all(client.get(key) for key in constants.CLIENT_MANDATORY_DETAILS)
    org_check = all(org.get(key) for key in constants.ORGANISATION_MANDATORY_DETAILS)
    return client_check and org_check


async def update_client_profile_details(params: ClientInfoUpdateRequestV2, token: dict[str, Any]) -> dict[str, Any]:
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

    organisation_exists = await core_service.read_one(Collections.ORGANIZATION, data_filter={'org_slug_id': client_exists['org_slug_id']})
    if not organisation_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_ORGANISATION_NOT_FOUND)

    await validators_helper.validate_model_metadata(params_dict=input_data)

    # if 'company_logo' in params:
    #     input_data['company_logo'] = params.company_logo
    #
    # if 'image_uri' in params:
    #     input_data['image_uri'] = params.image_uri

    if params.company_logo:
        await storage.verify_blob(params.company_logo, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        company_logo = await storage.generate_download_url(params.company_logo, False)
        input_data['company_logo'] = company_logo

    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        image_uri = await storage.generate_download_url(params.image_uri, False)
        input_data['image_uri'] = image_uri

    client_fields = ['title', 'first_name', 'last_name', 'image_uri', 'department', 'social_links', 'corporate_name']
    client_input_data = {key: value for key, value in input_data.items() if key in client_fields}
    organisation_input_data = {key: value for key, value in input_data.items() if key not in client_fields}
    if 'office_address' in organisation_input_data:
        organisation_input_data['office_address'] = [organisation_input_data['office_address']]

    client_update = ClientInfoUpdateDBV2(**client_input_data).model_dump(exclude_none=True, exclude_unset=True)
    organisation_update = OrganisationUpdateDB(**organisation_input_data).model_dump(exclude_none=True, exclude_unset=True)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            updated_client = await core_service.update_one(Collections.CLIENT_INFO, client_exists['_id'], update={'$set': client_update}, session=session)
            await core_service.update_one(Collections.ORGANIZATION, organisation_exists['_id'], update={'$set': organisation_update}, session=session)

    if params.first_name or params.last_name or params.image_uri or params.company_tagline or params.title:
        await comet_chat_service.update_user(updated_client, token)
    return {'message': 'Client profile details updated successfully'}


async def get_organisation_details(token: dict[str, Any]) -> dict[str, Any]:
    user_id = token['user_id']

    client_exists = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    if not client_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)
    aggregation: list[dict[str, Any]] = [
        {'$match': {'org_slug_id': client_exists['org_slug_id']}},
        {'$unwind': '$office_address'},  # Unwind the office_address array
        {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'office_address.country', 'foreignField': '_id', 'as': 'country_details'}},
        {'$unwind': '$country_details'},
        {'$lookup': {'from': Collections.STATES, 'localField': 'office_address.state', 'foreignField': '_id', 'as': 'state_details'}},
        {'$unwind': '$state_details'},
        {'$lookup': {'from': Collections.CITIES, 'localField': 'office_address.city', 'foreignField': '_id', 'as': 'city_details'}},
        {'$unwind': '$city_details'},
        {'$lookup': {'from': Collections.COMPANY_INDUSTRIES, 'localField': 'company_industry', 'foreignField': '_id', 'as': 'industry_details'}},
        {'$unwind': '$industry_details'},
        {
            '$project': {
                '_id': 1,
                'org_slug_id': 1,
                'sub-domain': 1,
                'company_name': 1,
                'company_tagline': 1,
                'company_strength': 1,
                'company_logo': 1,
                'social_links': 1,
                'updated_at': 1,
                'office_address.street_address': 1,
                'office_address.zip_code': 1,
                'office_address.building_number': 1,
                'office_address.country': {'_id': '$country_details._id', 'name': '$country_details.name'},
                'office_address.state': {'_id': '$state_details._id', 'name': '$state_details.name'},
                'office_address.city': {'_id': '$city_details._id', 'name': '$city_details.name'},
                'company_industry': {'_id': '$industry_details._id', 'name': '$industry_details.name'},
            }
        },
    ]
    organisation_exists = await core_service.query_read(Collections.ORGANIZATION, aggregate=aggregation)
    if not organisation_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_ORGANISATION_NOT_FOUND)

    return organisation_exists[0]


async def get_flextern_profile_percentage(user_id: str) -> dict[str, Any]:
    """
    Calculates profile percentage for the client based on the mandatory fields

    Args:
        user_id (str): A string representing the user ID.

    Returns:
        dict[str, Any]: A dictionary containing the user profile percentage.
    """
    existing_client = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    if not existing_client:
        return {'profile_completed': 0, 'values_missing': len(constants.FLEXTERN_CLIENT_MANDATORY_DETAILS)}

    filled_values = sum(1 for field in constants.FLEXTERN_CLIENT_MANDATORY_DETAILS if existing_client.get(field))

    percentage = round((filled_values / len(constants.FLEXTERN_CLIENT_MANDATORY_DETAILS)) * 100)
    empty_keys = [field for field in constants.FLEXTERN_CLIENT_MANDATORY_DETAILS if not existing_client.get(field)]

    return {'profile_completed': percentage, 'values_missing': empty_keys}
