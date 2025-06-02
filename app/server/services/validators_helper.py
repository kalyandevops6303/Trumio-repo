from collections.abc import Awaitable
from typing import Any, Callable, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.static import enums, localization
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

    invalid_country_ids = await get_invalid_ids([country], Collections.COUNTRIES)
    if len(invalid_country_ids) != 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    state_result = await core_service.read_one(Collections.STATES, data_filter={'_id': state, 'is_deleted': False})
    if not state_result or state_result['country_id'] != country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    city_result = await core_service.read_one(Collections.CITIES, data_filter={'_id': city, 'is_deleted': False})
    if not city_result or city_result['state_id'] != state or city_result['country_id'] != country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CITY_NOT_FOUND)


async def check_languages(languages: list[str]) -> None:
    """
    Asynchronously checks if the given list of languages is valid by checking if each language is present in Collections.LANGUAGES.

    Args:
        languages: A list of strings representing the names of languages to be checked.

    Raises:
        HTTPException: If any of the languages in the languages parameter are not found in Collections.LANGUAGES.

    Returns:
        None
    """
    if not languages:
        return

    invalid_language_ids = await get_invalid_ids(languages, Collections.LANGUAGES)
    if invalid_language_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_LANGUAGE_NOT_FOUND + ', '.join(invalid_language_ids))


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
    skills = expertise.get('skills') or []

    invalid_skill_ids = await get_invalid_ids(skills, Collections.SKILLS)

    if invalid_skill_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SKILL_NOT_FOUND + ', '.join(invalid_skill_ids))

    tools = expertise.get('tools') or []

    invalid_tool_ids = await get_invalid_ids(tools, Collections.TOOLS)

    if invalid_tool_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TOOL_NOT_FOUND + ', '.join(invalid_tool_ids))


async def check_team_name(team_type: str, name: str, education_institute: Optional[str] = None) -> None:
    """
    Checks if a club/team with same name already exists for a university
    Args:
        name: Name of the club/team to check
        education_institute: Institute id to check the club name

    Raises:
        HTTPException: If club/team already exists.

    Returns:
        None
    """

    filters = {'name': name, 'team_type': team_type, 'creation_status': {'$ne': enums.TeamCreationStatus.DRAFT.value}}
    if team_type == enums.TeamType.CLUB.value and education_institute:
        filters.update({'education_institute': education_institute})

    existing_team = await core_service.read_one(Collections.TEAM_INFO, data_filter=filters)

    if existing_team:
        error_detail = localization.EXCEPTION_CLUB_WITH_SAME_NAME_ALREADY_EXISTS if team_type == enums.TeamType.CLUB.value else localization.EXCEPTION_TEAM_WITH_SAME_NAME_ALREADY_EXISTS
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_detail)


async def check_project_area_of_interest(project_area_of_interest: dict[str, Any]) -> None:
    await check_expertise(project_area_of_interest)

    if area := project_area_of_interest.get('area') or None:
        invalid_area_id = await get_invalid_ids([area], Collections.PROJECT_AREA)
        if invalid_area_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_PROJECT_AREA_NOT_FOUND + ', '.join(invalid_area_id))


async def check_education_details(educations: list[dict[str, Any]]) -> None:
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
    institute: list[str] = [education.get('institution') for education in educations or []]

    invalid_institute_ids = await get_invalid_ids(institute, Collections.EDUCATION_INSTITUTES)
    if invalid_institute_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND + ', '.join(invalid_institute_ids))

    degree: list[str] = [education.get('education') for education in educations if education.get('education')]
    invalid_degree_ids = await get_invalid_ids(degree, Collections.EDUCATION)

    if invalid_degree_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND + ', '.join(invalid_degree_ids))


async def check_flextern_education_details(education: dict[str, Any]) -> None:
    institution = education.get('institution')
    if not institution:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND)

    education_value = education.get('education')
    if not education_value:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND)

    invalid_institute_ids = await get_invalid_ids([institution], Collections.EDUCATION_INSTITUTES)
    if invalid_institute_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND + ', ' + institution)

    invalid_degree_ids = await get_invalid_ids([education_value], Collections.EDUCATION)
    if invalid_degree_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND + ', ' + education_value)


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
    invalid_role = await get_invalid_ids([role], Collections.TALENT_ROLES)
    if invalid_role:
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
    invalid_currency = await get_invalid_ids([currency], Collections.CURRENCY)
    if invalid_currency:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CURRENCY_NOT_FOUND)


async def get_invalid_ids(ids: list[str], collection: str) -> list[str]:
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

    query = {'_id': {'$in': ids}, 'is_deleted': False}

    result = await core_service.read_many(collection, data_filter=query)
    result_ids = [item['_id'] for item in result]

    return [id for id in ids if id not in result_ids]


async def check_timezone(timezone: str) -> None:
    timezone_exists = await core_service.read_one(Collections.TIMEZONES, data_filter={'_id': timezone, 'is_deleted': False})
    if not timezone_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TIMEZONE_NOT_FOUND)


async def check_company_industry(company_industry) -> None:
    company_industry_exists = await core_service.read_one(Collections.COMPANY_INDUSTRIES, data_filter={'_id': company_industry, 'is_deleted': False})
    if not company_industry_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INDUSTRY_NOT_FOUND)


async def check_services(services) -> None:
    invalid_service_ids = await get_invalid_ids(services, Collections.SERVICES)

    if invalid_service_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SERVICE_NOT_FOUND + ', '.join(invalid_service_ids))


async def validate_model_metadata(params_dict: dict[str, Any]):
    country = params_dict.get('current_residency', {}).get('country')
    existing_country = await core_service.read_one(Collections.COUNTRIES, data_filter={'_id': country, 'is_deleted': False})
    if not existing_country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    client_country = params_dict.get('office_address', {}).get('country')
    client_state = params_dict.get('office_address', {}).get('state')
    client_city = params_dict.get('office_address', {}).get('city')
    if all([client_country, client_state, client_city]):
        await check_residency(client_country, client_state, client_city)

    languages = params_dict.get('languages_read', []) + params_dict.get('languages_write', []) + params_dict.get('languages_speak', [])
    await check_languages(languages)

    fields_to_check: list[tuple[str, Callable[[Any], Awaitable[None]]]] = [
        ('expertise', check_expertise),
        ('educational_institute', check_education_details),
        ('role', check_role),
        ('currency_preference', check_currency),
        ('languages_supported', check_languages),
        ('timezone', check_timezone),
        ('services', check_services),
        ('company_industry', check_company_industry),
        ('project_area_of_interest', check_project_area_of_interest),
    ]

    for field, check_func in fields_to_check:
        if params_dict.get(field):
            await check_func(params_dict[field])

    expertise = {'skills': params_dict.get('skills'), 'tools': params_dict.get('tools')}
    if any(expertise.values()):
        await check_expertise(expertise)

    if timezone := params_dict.get('availability', {}).get('timezone'):
        await check_timezone(timezone)


async def validate_model_metadata_flextern(params_dict: dict[str, Any]):
    country = params_dict.get('current_residency', {}).get('country')
    existing_country = await core_service.read_one(Collections.COUNTRIES, data_filter={'_id': country, 'is_deleted': False})
    if not existing_country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    languages = params_dict.get('languages_read', []) + params_dict.get('languages_write', []) + params_dict.get('languages_speak', [])
    await check_languages(languages)

    fields_to_check: list[tuple[str, Callable[[Any], Awaitable[None]]]] = [
        ('expertise', check_expertise),
        ('educational_institute', check_flextern_education_details),
        ('role', check_role),
        ('currency_preference', check_currency),
        ('languages_supported', check_languages),
        ('timezone', check_timezone),
        ('services', check_services),
        ('company_industry', check_company_industry),
        ('project_area_of_interest', check_project_area_of_interest),
        ('other_educational_institutes', check_education_details),
    ]

    for field, check_func in fields_to_check:
        if params_dict.get(field):
            await check_func(params_dict[field])

    expertise = {'skills': params_dict.get('skills'), 'tools': params_dict.get('tools')}
    if any(expertise.values()):
        await check_expertise(expertise)

    if timezone := params_dict.get('availability', {}).get('timezone'):
        await check_timezone(timezone)


async def validate_team_request(params: dict[str, Any]):
    if not params.get('introduction'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INTRODUCTION_REQUIRED)
    if not params.get('services'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_SERVICES_REQUIRED)
    if len(params['services']) < 1 or len(params['services']) > 5:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_SERVICES_LENGTH_VALIDATION)
    if not params.get('availability'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_AVAILABILITY_REQUIRED)


async def validate_club_request(params: dict[str, Any]):
    if not params.get('email'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_EMAIL_REQUIRED)
    if not params.get('email_code'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_EMAIL_CODE_REQUIRED)
    if not params.get('website'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_WEBSITE_REQUIRED)
    if not params.get('education_institute'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_REQUIRED)
    await check_education_details([{'institution': params['education_institute']}])
    if not params.get('interests'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INTERESTS_REQUIRED)
    if len(params['interests']) < 1 or len(params['interests']) > 5:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INTERESTS_LENGTH_VALIDATION)


async def check_flextern_delegate_client(user_id: str):
    existing_delegate = await core_service.read_one(
        Collections.FLEXTERN_INVITATION, data_filter={'invitee.user_id': user_id, 'invitation_type': enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE, 'user_status': 'REGISTERED'}
    )

    return bool(existing_delegate), existing_delegate


async def check_flextern_client(user_id: str):
    existing_client = await core_service.read_one(
        Collections.FLEXTERN_INVITATION, data_filter={'invitee.user_id': user_id, 'invitation_type': enums.FlexternInvitationType.FLEXTERN_CLIENT, 'user_status': 'REGISTERED'}
    )

    return bool(existing_client), existing_client
