from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.client_info import ClientInfoCreateDB, ClientInfoCreateRequest, ClientInfoUpdateDB, ClientInfoUpdateRequest, Interest
from app.server.models.talent_info import EducationInstitute
from app.server.models.users import UserUpdateDB
from app.server.models.users_availability import UsersAvailabilityCreateDB, UsersAvailabilityUpdateDB
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.vendor import storage

# from app.server.vendor.cometchat.utils import create_user as create_chat_user
# from app.server.vendor.cometchat.utils import update_user as update_chat_user


async def create_client_account(params: ClientInfoCreateRequest, token=dict[str, Any]) -> dict[str, Any]:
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
    client_data = params.dict(exclude_none=True)
    client_details = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    user_update = UserUpdateDB(checkpoint=enums.Checkpoint.PROFILE_DETAILS).dict(exclude_none=True)
    update_user = False
    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png'], False)
        client_data['image_uri'] = await storage.generate_download_url(params.image_uri, False)
    if client_details:
        client_info = ClientInfoUpdateDB(**client_data).dict(exclude_none=True)
    else:
        client_data['user_id'] = user_id
        client_info = ClientInfoCreateDB(**client_data).dict()
        update_user = True

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            client_info = await core_service.update_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id}, update={'$set': client_info}, upsert=True, session=session)
            if update_user:
                user_update = await core_service.update_one(Collections.USERS, user_id, update={'$set': user_update}, session=session)
    # chat_response = await create_chat_user(token)
    # if not chat_response.get('error'):
    #     comet_chat_token = chat_response['data']['authToken']
    #     return {'message': 'Talent account created successfully', 'comet_chat_token': comet_chat_token}
    return {'message': 'Client account created successfully'}


async def update_client_profile_details(params: ClientInfoUpdateRequest, token=dict[str, Any]) -> dict[str, Any]:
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
    client_data = params.dict(exclude_none=True)
    user_id = token['user_id']
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    client_exists = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    if not client_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)

    await check_all_ids(params)
    if params.company_logo:
        await storage.verify_blob(params.company_logo, ['image/jpg', 'image/jpeg', 'image/png'], False)
        client_data['company_logo'] = await storage.generate_download_url(params.company_logo, False)

    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png'], False)
        client_data['image_uri'] = await storage.generate_download_url(params.image_uri, False)

    change_availability = False
    if params.availability:
        if not params.availability.weekdays_avl and not params.availability.weekends_avl:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_AVAILABILITY_DATA)
        change_availability = True
        availability_exists = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id})
        if availability_exists:
            availability_data = UsersAvailabilityUpdateDB(**client_data['availability']).dict(exclude_none=True)
            avail = (False, availability_data)  # False means create is false i.e. we need to update on the database
        else:
            availability_data = UsersAvailabilityCreateDB(user_id=user_id, **client_data['availability']).dict(exclude_none=True)
            availability_data['entity'] = enums.ProfileType.CLIENT
            avail = (True, availability_data)  # True means create is true i.e. we need to create on the database
        del client_data['availability']

    client_update = ClientInfoUpdateDB(**client_data).dict(exclude_none=True)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            client_update = await core_service.update_one(Collections.CLIENT_INFO, client_exists['_id'], update={'$set': client_update}, session=session)
            # if user_update:
            # user_update = await core_service.update_one(Collections.USERS, user_details['_id'], update={'$set': user_update}, session=session)
            if change_availability:
                (crate_availibility, availability_data) = avail
                if crate_availibility:
                    await core_service.create_one(Collections.USER_AVAILABILITY, availability_data, session=session)
                else:
                    await core_service.update_one(Collections.USER_AVAILABILITY, availability_exists['_id'], update={'$set': availability_data}, session=session)

    # if params.first_name or params.last_name or params.image_uri:
    #     await update_chat_user(client_update)
    return {'message': 'Client profile details updated successfully'}


async def check_residency(country: str, state: str, city: str):
    """
    Asynchronously checks if the given country, state, and city are valid and exist in the database.

    Args:
        country (str): A string representing the country ID.
        state (str): A string representing the state ID.
        city (str): A string representing the city ID.

    Raises:
        HTTPException: If the country, state, or city is not found in the database.

    Returns:
        None.
    """

    country_result = await check_if_id_is_valid([country], Collections.COUNTRIES)
    if len(country_result) != 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    state_result = await core_service.read_one(Collections.STATES, data_filter={'_id': state})
    if not state_result or state_result['country_id'] != country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    city_result = await core_service.read_one(Collections.CITIES, data_filter={'_id': city})
    if not city_result or city_result['state_id'] != state or city_result['country_id'] != country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CITY_NOT_FOUND)


async def check_expertise(expertise: Interest):
    """
    Checks the validity of expertise dictionary by validating its skills and tools.

    Args:
        expertise: A dictionary that contains 'skills' and 'tools' keys.

    Raises:
        HTTPException: If any of the skills or tools is not valid.

    Returns:
        None
    """
    skills = expertise.skills or []

    skills_result = await check_if_id_is_valid(skills, Collections.SKILLS)

    if skills_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SKILL_NOT_FOUND + ', '.join(skills_result))

    tools = expertise.tools or []

    tools_result = await check_if_id_is_valid(tools, Collections.TOOLS)

    if tools_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TOOL_NOT_FOUND + ', '.join(tools_result))


async def check_education_details(educations: list[EducationInstitute]):
    """
    Validates a list of education institutes and degrees to ensure that they exist in the database.

    Args:
        educations (list[EducationInstitute]): A list of EducationInstitute objects containing the institutes and
            degrees to be validated.

    Raises:
        HTTPException: If an institute or degree is not found in the database.

    Returns:
        None
    """
    institute = [education.institution for education in educations or []]

    institute_result = await check_if_id_is_valid(institute, Collections.EDUCATION_INSTITUTES)
    if institute_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND + ', '.join(institute_result))

    degree = [education.education for education in educations or []]

    degree_result = await check_if_id_is_valid(degree, Collections.EDUCATION)

    if degree_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND + ', '.join(degree_result))


async def check_currency(currency: str):
    """
    Asynchronously checks if a given currency is valid by verifying its ID.

    Args:
        currency (str): A string representation of a currency.

    Raises:
        HTTPException: If the given currency is not valid.

    Returns:
        None
    """
    currency_result = await check_if_id_is_valid([currency], Collections.CURRENCY)
    if currency_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CURRENCY_NOT_FOUND)


async def check_company_industry(industry: str):
    """
    Asynchronously checks if a given company industry is valid by verifying its ID.

    Args:
        industry (str): A string representation of a company industry.

    Raises:
        HTTPException: If the given company industry is not valid.

    Returns:
        None
    """
    industry_result = await check_if_id_is_valid([industry], Collections.COMPANY_INDUSTRIES)
    if industry_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INDUSTRY_NOT_FOUND)


async def check_if_id_is_valid(ids: list[str], collection: str) -> list[str]:
    """
    Asynchronously checks if a given list of ids are valid by querying a MongoDB collection.

    Args:
        ids (list[str]): A list of string ids to check.
        collection (str): The name of the MongoDB collection to query.

    Returns:
        list[str]: A list of valid ids found in the collection.
    """
    if not ids:
        return []

    query = {'_id': {'$in': ids}}

    result = await core_service.read_many(collection, data_filter=query)

    return [item['_id'] for item in result if item['_id'] not in ids]


async def check_all_ids(params: ClientInfoUpdateRequest):
    """
    Asynchronously checks all the given parameters for validity.

    Args:
        params: A ClientInfoUpdateRequest object containing the following optional parameters:
            - office_address: A dictionary containing the country, state and city of the client's office address.
            - educational_institute: A string representing the name of the client's educational institution.
            - company_industry: A string representing the client's company industry.
            - project_area_of_interest: A string representing the client's area of interest for the project.
            - currency_preference: A string representing the client's preferred currency.

    Returns:
        None. The function does not return anything, but it calls corresponding validation functions for each non-empty parameter.
    """
    if params.office_address:
        country = params.office_address.country
        state = params.office_address.state
        city = params.office_address.city
        await check_residency(country, state, city)

    if params.educational_institute:
        await check_education_details(params.educational_institute)

    if params.company_industry:
        await check_company_industry(params.company_industry)

    if params.project_area_of_interest:
        await check_expertise(params.project_area_of_interest)

    if params.currency_preference:
        await check_currency(params.currency_preference)
