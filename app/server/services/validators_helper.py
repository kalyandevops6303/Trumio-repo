from collections.abc import Awaitable
from typing import Any, Callable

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


async def check_expertise(expertise: dict[str, Any]) -> None:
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


async def check_education_details(educations: list[EducationInstitute]) -> None:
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


async def check_role(role: str) -> None:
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


async def check_currency(currency: str) -> None:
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


async def check_timezone(timezone) -> None:
    timezone_exists = await core_service.read_one(Collections.TIMEZONES, data_filter={'abbreviation': timezone})
    if not timezone_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TIMEZONE_NOT_FOUND)


async def check_services(services) -> None:
    services_result = await check_if_id_is_valid(services, Collections.SERVICES)

    if services_result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SERVICE_NOT_FOUND + ', '.join(services_result))


async def validate_model_metadata(params_dict: dict[str, Any]):
    country = params_dict.get('current_residency', {}).get('country')
    state = params_dict.get('current_residency', {}).get('state')
    city = params_dict.get('current_residency', {}).get('city')
    if all([country, state, city]):
        await check_residency(country, state, city)

    languages = params_dict.get('languages_read', []) + params_dict.get('languages_write', []) + params_dict.get('languages_speak', [])
    await check_languages(languages)

    # Define the types for the check functions.
    CheckFunction = Callable[[Any], Awaitable[None]]

    fields_to_check: list[tuple[str, CheckFunction]] = [
        ('expertise', check_expertise),
        ('educational_institute', check_education_details),
        ('role', check_role),
        ('currency_preference', check_currency),
        ('languages_supported', check_languages),
        ('timezone', check_timezone),
        ('services', check_services),
    ]

    for field, check_func in fields_to_check:
        if params_dict.get(field):
            await check_func(params_dict[field])

    expertise = {'skills': params_dict.get('skills'), 'tools': params_dict.get('tools')}
    if any(expertise.values()):
        await check_expertise(expertise)
