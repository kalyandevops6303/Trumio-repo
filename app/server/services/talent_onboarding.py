from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.talent_info import TalentInfoCreateDB, TalentInfoCreateRequest, TalentInfoUpdateDB, TalentInfoUpdateOnboardingDB, TalentInfoUpdateRequest
from app.server.models.users import UserUpdateDB
from app.server.models.users_availability import UsersAvailabilityCreateDB, UsersAvailabilityUpdateDB
from app.server.static import enums, localization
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
    # sourcery skip: low-code-quality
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

    # if params.current_residency:
    #     country = params.current_residency.country
    #     state = params.current_residency.state
    #     city = params.current_residency.city
    #     await check_residency(country, state, city)

    # if params.languages_read or params.languages_speak or params.languages_write:
    #     languages = params.languages_read + params.languages_speak + params.languages_write
    #     await check_languages(languages)

    # if params.expertise:
    #     await check_expertise(params.expertise.dict())

    # if params.educational_institute:
    #     await check_education_details(params.educational_institute)

    # if params.role:
    #     await check_role(params.role.dict())

    # if params.currency_preference:
    #     await check_currency(params.currency_preference.dict())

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


# async def check_residency(country: str, state: str, city: str):
#     country_result = await check_if_id_is_valid([country], Collections.COUNTRIES)
#     if len(country_result) == 0:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

#     state_result = await core_service.read_one(Collections.STATES, data_filter={'_id': state})
#     if not state_result or state_result['country_id'] != country:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_STATE_NOT_FOUND)

#     city_result = await core_service.read_one(Collections.CITIES, data_filter={'_id': city})
#     if not city_result or city_result['state_id'] != state or city_result['country_id'] != country:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CITY_NOT_FOUND)


# async def check_languages(languages: list[str]):
#     langugage_result = await check_if_id_is_valid(languages, Collections.LANGUAGES)

#     if language_delta := [item for item in languages if item not in langugage_result]:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=(localization.EXCEPTION_LANGUAGE_NOT_FOUND + ', '.join(language_delta)))


# async def check_expertise(expertise: dict[str, Any]):
#     skills = expertise['skills'] or []

#     skills_result = await check_if_id_is_valid(skills, Collections.SKILLS)

#     if skills_delta := [item for item in skills if item not in skills_result]:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=(localization.EXCEPTION_SKILL_NOT_FOUND + ', '.join(skills_delta)))

#     tools = expertise['tools'] or []

#     tools_result = await check_if_id_is_valid(tools, Collections.TOOLS)

#     if tools_delta := [item for item in tools if item not in tools_result]:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=(localization.EXCEPTION_TOOL_NOT_FOUND + ', '.join(tools_delta)))


# async def check_education_details(educations: dict[str, Any]):
#     institute = [education['institution'] for education in educations or []]

#     institute_result = await check_if_id_is_valid(institute, Collections.EDUCATION_INSTITUTES)
#     if len(institute_result) < len(institute):
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND)

#     degree = [education['education']] or []

#     degree_result = await check_if_id_is_valid(degree, Collections.EDUCATION)

#     if len(degree_result) == 0:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND)


# async def check_role(role: str):
#     role_result = await check_if_id_is_valid([role], Collections.TALENT_ROLES)
#     if len(role_result) == 0:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_ROLE_NOT_FOUND)


# async def check_currency(currency: str):
#     currency_result = await check_if_id_is_valid([currency], Collections.CURRENCY)
#     if len(currency_result) == 0:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CURRENCY_NOT_FOUND)


# async def check_if_id_is_valid(ids: list[str], collection: str) -> list[str]:
#     if not ids:
#         return []

#     query = {'_id': {'$in': ids}}

#     result = await core_service.read_many(collection, data_filter=query)

#     return [item['_id'] for item in result if item['_id'] not in ids]
