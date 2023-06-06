from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.languages import LanguageCreateDB, LanguageCreateRequest, LanguageUpdateDB, LanguageUpdateRequest
from app.server.static import localization
from app.server.static.collections import Collections


async def create_language(params: LanguageCreateRequest):
    """
    Creates a new language in the database.

    Args:
        params: A `LanguageCreateRequest` object containing the language's information.

    Returns:
        A dictionary containing the newly created language's information.

    Raises:
        HTTPException: If a language with the same name already exists.
    """

    language = params.dict(exclude_none=True)

    language_exists = await core_service.read_one(Collections.LANGUAGES, data_filter={'language': params.language})

    if language_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_LANGUAGE_EXISTS)

    language = LanguageCreateDB(**language)

    await core_service.create_one(Collections.LANGUAGES, language)

    return {'message': 'Language created successfully!'}


async def create_language_batch(params: list[LanguageCreateRequest]):
    """
    Creates a batch of language objects in the database.

    Args:
        params: A list of LanguageCreateRequest objects representing the languages to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    languages_name_params = list({language.language for language in params})
    languages_exists = await core_service.read_many(Collections.LANGUAGES, data_filter={'language': {'$in': languages_name_params}})
    languages_exists = [language['language'] for language in languages_exists]
    languages = [language for language in params if language.language not in languages_exists]
    # remove duplicate entries present in the request
    languages_to_create = []
    if len(languages_name_params) < len(params):
        languages_name = []
        for language in languages:
            language = language.dict()
            if language['language'] not in languages_name:
                languages_to_create.append(language)
                languages_name.append(language['language'])
    else:
        languages_to_create = [language.dict() for language in languages]

    create_languages = [LanguageCreateDB(**language).dict() for language in languages_to_create]

    await core_service.create_many(Collections.LANGUAGES, create_languages)

    return {'message': 'Language batch created successfully!'}


async def get_all_language() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.LANGUAGES, data_filter={})


async def update_language(params: LanguageUpdateRequest) -> dict[str, Any]:
    """
    Updates a language in the database.

    Args:
        params: A `LanguageUpdateRequest` object containing the language's information.

    Returns:
        A dictionary containing the updated language's information.

    Raises:
        HTTPException: If a language with the same name does not exist.
    """

    language = params.dict(exclude_none=True)

    language_exists = await core_service.read_one(Collections.LANGUAGES, data_filter={'_id': params.id})

    if not language_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_LANGUAGE_NOT_FOUND)

    language = LanguageUpdateDB(language=params.language).dict(exclude_none=True)

    return await core_service.update_one(Collections.LANGUAGES, data_filter={'_id': params.id}, update={'$set': language})


async def delete_language(language_id: str):
    """
    Asynchronously deletes a language from the database.

    Args:
        language_id (str): A string representing the id of the language to delete.

    Returns:
        Awaitable: An awaitable that resolves when the operation is complete.
    """
    await core_service.delete_one(Collections.LANGUAGES, data_filter={'_id': language_id})

    return {'message': 'Language deleted successfully!'}
