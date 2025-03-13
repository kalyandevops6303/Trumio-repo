from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.languages import LanguageCreateDB, LanguageCreateRequest, LanguageUpdateDB, LanguageUpdateRequest
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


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

    language = params.model_dump(exclude_none=True)

    language_exists = await core_service.read_one(Collections.LANGUAGES, data_filter={'name': params.name})

    if language_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_LANGUAGE_EXISTS)

    language = LanguageCreateDB(**language)

    await core_service.create_one(Collections.LANGUAGES, language.model_dump())

    return {'message': 'Language created successfully!'}


async def create_language_batch(params: list[LanguageCreateRequest]):
    """
    Creates a batch of language objects in the database.

    Args:
        params: A list of LanguageCreateRequest objects representing the languages to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_languages = [language.model_dump() for language in params]
    languages = json_utils.filter_duplicates(total_languages)
    create_languages = [LanguageCreateDB(**language).model_dump() for language in languages]

    update_queries = [core_service.update_query(data_filter=language, update={'$set': language}, upsert=True) for language in create_languages]

    await core_service.bulk_write(Collections.LANGUAGES, update_queries)

    return {'message': 'Language batch created successfully!'}


async def get_all_language() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.LANGUAGES, data_filter={'is_deleted': False}, options=constants.LANGUAGES_DATA_FIELDS, sort={'name': 1})


async def get_all_language_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of language data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by language name.

    Returns:
        list[dict[str, Any]]: A list of language data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.LANGUAGES_DATA_FIELDS}]
        if search_query
        else [{'$project': constants.LANGUAGES_DATA_FIELDS}, {'$sort': {'name': 1}}]
    )
    return await core_service.query_read(collection_name=Collections.LANGUAGES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_language(language_id: str, params: LanguageUpdateRequest) -> dict[str, Any]:
    """
    Updates a language in the database.

    Args:
        language_id (str): A string representing the id of the language to update.
        params: A `LanguageUpdateRequest` object containing the language's information.

    Returns:
        A dictionary containing the updated language's information.

    Raises:
        HTTPException: If a language with the same name does not exist.
    """

    language = params.model_dump(exclude_none=True)

    language_exists = await core_service.read_one(Collections.LANGUAGES, data_filter={'_id': language_id})

    if not language_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_LANGUAGE_NOT_FOUND)

    language = LanguageUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.LANGUAGES, data_filter={'_id': language_id}, update={'$set': language})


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
