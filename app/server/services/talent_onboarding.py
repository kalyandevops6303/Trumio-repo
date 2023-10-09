from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.talent_info import EducationInstitute, TalentInfoCreateDB, TalentInfoCreateRequest, TalentInfoUpdateDB, TalentInfoUpdateRequest
from app.server.models.users import UserUpdateDB
from app.server.models.users_availability import UsersAvailabilityCreateDB, UsersAvailabilityUpdateDB
from app.server.static import aggregate, constants, enums, localization
from app.server.static.collections import Collections
from app.server.vendor import storage

# from app.server.vendor.cometchat.utils import create_user as create_chat_user
# from app.server.vendor.cometchat.utils import update_user as update_chat_user


async def create_talent_account(params: TalentInfoCreateRequest, token=dict[str, Any]) -> dict[str, Any]:
    """
    Creates a talent account details for a user.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account creation parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the success message.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    user_id = token['user_id']
    talent_data = params.dict(exclude_none=True)
    talent_details = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id})
    user_update = UserUpdateDB(checkpoint=enums.Checkpoint.PROFILE_DETAILS).dict(exclude_none=True)
    update_user = False
    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png'], False)
        talent_data['image_uri'] = await storage.generate_download_url(params.image_uri, False)
    if talent_details:
        talent_info = TalentInfoUpdateDB(**talent_data).dict(exclude_none=True)
    else:
        talent_data['user_id'] = user_id
        talent_info = TalentInfoCreateDB(**talent_data).dict()
        update_user = True

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            talent_info = await core_service.update_one(Collections.TALENT_INFO, data_filter={'user_id': user_id}, update={'$set': talent_info}, upsert=True, session=session)
            if update_user:
                user_update = await core_service.update_one(Collections.USERS, user_id, update={'$set': user_update}, session=session)
    # chat_response = await create_chat_user(token)
    # if not chat_response.get('error'):
    #     comet_chat_token = chat_response['data']['authToken']
    #     return {'message': 'Talent account created successfully', 'comet_chat_token': comet_chat_token}
    return {'message': 'Talent account created successfully'}


async def update_talent_profile_details(params: TalentInfoUpdateRequest, token=dict[str, Any]) -> dict[str, Any]:
    """
    Updates a talent profile details.

    Args:
        params: An instance of TalentInfoCreateRequest containing the talent account update parameters.
        token: A dictionary containing the user's token information.

    Returns:
        A dictionary containing the success message.

    Raises:
        HTTPException: If the user is not found, is deleted, or if a talent account already exists for the user.
    """
    talent_data = params.dict(exclude_none=True)
    user_id = token['user_id']
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not user_details or user_details['is_deleted']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id})
    if not talent_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    await check_all_ids(params)
    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png'], False)
        talent_data['image_uri'] = await storage.generate_download_url(params.image_uri, False)
    change_availability = False
    if params.availability:
        if not params.availability.weekdays_avl and not params.availability.weekends_avl:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_AVAILABILITY_DATA)
        change_availability = True
        availability_exists = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id})
        if availability_exists:
            availability_data = UsersAvailabilityUpdateDB(**talent_data['availability']).dict(exclude_none=True)
            avail = (False, availability_data)  # False means create is false i.e. we need to update on the database
        else:
            availability_data = UsersAvailabilityCreateDB(user_id=user_id, **talent_data['availability']).dict(exclude_none=True)
            avail = (True, availability_data)  # True means create is true i.e. we need to create on the database
        del talent_data['availability']
    talent_update = TalentInfoUpdateDB(**talent_data).dict(exclude_none=True)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            talent_update = await core_service.update_one(Collections.TALENT_INFO, talent_exists['_id'], update={'$set': talent_update}, session=session)
            # if user_update:
            # user_update = await core_service.update_one(Collections.USERS, user_details['_id'], update={'$set': user_update}, session=session)
            if change_availability:
                (crate_availibility, availability_data) = avail
                if crate_availibility:
                    await core_service.create_one(Collections.USER_AVAILABILITY, availability_data, session=session)
                else:
                    await core_service.update_one(Collections.USER_AVAILABILITY, availability_exists['_id'], update={'$set': availability_data}, session=session)
    # if params.first_name or params.last_name or params.image_uri:
    #     await update_chat_user(talent_update)
    return {'message': 'Talent Updated Successfully'}


async def set_checkpoint_to_complete(user_id: str) -> dict[str, Any]:
    """
    Set a checkpoint to complete for a user.

    Args:
        user_id (str): The ID of the user.

    Returns:
        dict[str, Any]: A dictionary containing the message 'Checkpoint updated successfully'.
    """
    user_update = {'$set': {'checkpoint': enums.Checkpoint.COMPLETE}}

    await core_service.update_one(Collections.USERS, data_filter={'_id': user_id}, update=user_update)

    return {'message': 'Checkpoint updated successfully'}


async def get_user_details(user_id: str, user_type: enums.Role) -> dict[str, Any]:
    """
    Retrieves the details of a user based on their user ID and user type.

    Args:
        user_id (str): The ID of the user.
        user_type (enums.Role): The type of user.

    Returns:
        dict[str, Any]: A dictionary containing the user details. If no user is found, an empty dictionary is returned.
    """
    aggregate_query: list[dict[str, Any]] = []
    pipeline_query: list[dict[str, Any]] = [{'$match': {'$expr': {'$and': [{'$eq': ['$user_id', '$$user_id']}]}}}]
    if user_type == enums.Role.TALENT:
        pipeline_query.extend(aggregate.TALENT_INFO)
        aggregate_query = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_id', 'foreignField': '_id', 'as': 'phone_country'}},
            {'$unwind': {'path': '$phone_country', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'phone_country': {'$ifNull': ['$phone_country', {}]}}},
            {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': '_id', 'foreignField': 'user_id', 'as': 'availability'}},
            {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
            {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'availability.timezone', 'foreignField': '_id', 'as': 'availability.timezone'}},
            {'$unwind': {'path': '$availability.timezone', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.TALENT_INFO, 'let': {'user_id': '$_id'}, 'pipeline': pipeline_query, 'as': 'talent_info'}},
            {'$unwind': {'path': '$talent_info', 'preserveNullAndEmptyArrays': True}},
            {'$project': constants.TALENT_FIELDS},
        ]
    else:
        pipeline_query.extend(aggregate.CLIENT_INFO)
        aggregate_query = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_id', 'foreignField': '_id', 'as': 'phone_country'}},
            {'$unwind': {'path': '$phone_country', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'phone_country': {'$ifNull': ['$phone_country', {}]}}},
            {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': '_id', 'foreignField': 'user_id', 'as': 'availability'}},
            {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
            {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'availability.timezone', 'foreignField': '_id', 'as': 'availability.timezone'}},
            {'$unwind': {'path': '$availability.timezone', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'let': {'user_id': '$_id'}, 'pipeline': pipeline_query, 'as': 'client_info'}},
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
            {'$project': constants.CLIENT_FIELDS},
        ]
    user_details = await core_service.query_read(Collections.USERS, aggregate_query)
    user_details = user_details[0] if user_details else {}
    return user_details


async def get_user_profile_percentage(user_id: str, user_type: enums.Role) -> dict[str, Any]:
    """
    Asynchronously gets the user profile percentage.

    Args:
        user_id (str): A string representing the user ID.
        user_type (enums.Role): A string representing the user type.

    Returns:
        dict[str, Any]: A dictionary containing the user profile percentage.
    """
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'user_id': user_id}},
        {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'availability'}},
        {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
        {
            '$project': {
                '_id': 0,
                'user_id': 0,
                'created_at': 0,
                'updated_at': 0,
                'is_deleted': 0,
                'availability._id': 0,
                'availability.user_id': 0,
                'availability.created_at': 0,
                'availability.updated_at': 0,
                'availability.is_deleted': 0,
                'projects_listed_count': 0,
                'rating': 0,
                'projects_worked_on_count': 0,
                'languages_write': 0,
                'languages_read': 0,
                'languages_speak': 0,
            }
        },
    ]
    collection_name = Collections.TALENT_INFO if user_type == enums.Role.TALENT else Collections.CLIENT_INFO
    user_details = await core_service.query_read(collection_name, aggregate_query)
    user_details = user_details[0] if user_details else {}
    total_values, empty_keys = count_empty_fields(user_details)
    filled_values = total_values - len(empty_keys)
    percentage = round((filled_values / total_values) * 100)
    return {'profile_completed': percentage, 'values_missing': empty_keys}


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


async def check_languages(languages: list[str]):
    """
    Asynchronously checks if the given list of languages is valid by checking if each language is present in Collections.LANGUAGES.

    Args:
        languages: A list of strings representing the names of languages to be checked.

    Raises:
        HTTPException: If any of the languages in the languages parameter are not found in Collections.LANGUAGES.

    Returns:
        None
    """
    language_result = await check_if_id_is_valid(languages, Collections.LANGUAGES)

    if language_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_LANGUAGE_NOT_FOUND + ', '.join(language_result))


async def check_expertise(expertise: dict[str, Any]):
    """
    Checks the validity of expertise dictionary by validating its skills and tools.

    Args:
        expertise: A dictionary that contains 'skills' and 'tools' keys.

    Raises:
        HTTPException: If any of the skills or tools is not valid.

    Returns:
        None
    """
    skills = expertise['skills'] or []

    skills_result = await check_if_id_is_valid(skills, Collections.SKILLS)

    if skills_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SKILL_NOT_FOUND + ', '.join(skills_result))

    tools = expertise['tools'] or []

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


async def check_role(role: str):
    """
    An asynchronous function that checks if a given role is valid.

    Args:
        role (str): A string representing the role to be checked.

    Raises:
        HTTPException: If the role is not found.

    Returns:
        None
    """
    role_result = await check_if_id_is_valid([role], Collections.TALENT_ROLES)
    if role_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_ROLE_NOT_FOUND)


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


async def check_all_ids(params: TalentInfoUpdateRequest):
    """
    Check all the provided parameters for validity, and raise an error if any of them is invalid.

    Args:
        params: A TalentInfoUpdateRequest instance containing all the parameters to check.

    Raises:
        An error if any of the parameters is invalid.

    Returns:
        None.
    """
    if params.current_residency:
        country = params.current_residency.country
        state = params.current_residency.state
        city = params.current_residency.city
        await check_residency(country, state, city)

    if params.languages_read or params.languages_speak or params.languages_write:
        languages = params.languages_read or []
        if params.languages_write:
            languages = languages + params.languages_write

        if params.languages_speak:
            languages = languages + params.languages_speak

        await check_languages(languages)

    if params.expertise:
        await check_expertise(params.expertise.dict())

    if params.educational_institute:
        await check_education_details(params.educational_institute)

    if params.role:
        await check_role(params.role)

    if params.currency_preference:
        await check_currency(params.currency_preference)


def count_empty_fields(dictionary: dict[str, Any]) -> tuple[int, list[str]]:
    """
    Count the number of empty fields in a dictionary.

    Args:
        dictionary (dict): The dictionary to be checked for empty fields.
        current_key (str, optional): The current key in the recursive call. Defaults to ''.

    Returns:
        Tuple[int, List[str]]: A tuple containing the total number of fields and a list of empty fields.
    """
    total_fields = 0
    empty_fields = []

    for key, value in dictionary.items():
        total_fields += 1

        if key in ['expertise', 'project_area_of_interest'] and value['skills'] == []:
            empty_fields.append(key)
            continue
        if key in ['current_residency', 'office_address'] and value['country'] == '':
            empty_fields.append(key)
            continue

        if value == '' or value == [] or value is None or value == {} or value == 0:
            empty_fields.append(key)

    return total_fields, empty_fields


async def get_talent(talent_id: str, validate_only=False) -> Optional[dict[str, Any]]:
    talent = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': talent_id})
    if not talent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)
    if validate_only:
        return None
    return talent
