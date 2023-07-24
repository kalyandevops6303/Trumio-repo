from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.talent_info import EducationInstitute
from app.server.static import localization
from app.server.static.collections import Collections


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


async def check_timezone(timezone):
    timezone_exists = await core_service.read_one(Collections.TIMEZONES, data_filter={'abbreviation': timezone})
    if not timezone_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TIMEZONE_NOT_FOUND)


async def check_metadata_breakup2(params_dict: dict[str, Any]):
    if params_dict.get('expertise'):
        await check_expertise(params_dict['expertise'])

    if params_dict.get('educational_institute'):
        await check_education_details(params_dict['educational_institute'])

    if params_dict.get('role'):
        await check_role(params_dict['role'])

    if params_dict.get('currency_preference'):
        await check_currency(params_dict['currency_preference'])

    if params_dict.get('languages_supported'):
        languages = params_dict['languages_supported']
        await check_languages(languages)

    if params_dict.get('timezone'):
        await check_timezone(params_dict['timezone'])


async def check_metadata_breakup1(params_dict: dict[str, Any]):
    if params_dict.get('current_residency'):
        country = params_dict['current_residency'].get('country')
        state = params_dict['current_residency'].get('state')
        city = params_dict['current_residency'].get('city')
        await check_residency(country, state, city)

    if params_dict.get('languages_read') or params_dict.get('languages_speak') or params_dict.get('languages_write'):
        languages = params_dict.get('languages_read', [])
        if params_dict.get('languages_write'):
            languages += params_dict['languages_write']

        if params_dict.get('languages_speak'):
            languages += params_dict['languages_speak']

        await check_languages(languages)


async def check_metadata_breakup3(params_dict: dict[str, Any]):
    expertise = {}
    if params_dict.get('skills'):
        expertise['skills'] = params_dict['skills']
    if params_dict.get('tools'):
        expertise['tools'] = params_dict['tools']
    if expertise:
        await check_expertise(expertise)

    if params_dict.get('services'):
        print('todo')


async def validate_model_metadata(params_dict: dict[str, Any]):
    # TODO - refactor this function
    await check_metadata_breakup1(params_dict)
    await check_metadata_breakup2(params_dict)
    await check_metadata_breakup3(params_dict)
