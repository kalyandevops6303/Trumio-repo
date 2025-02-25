from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.education_institutes import (
    EducationCreateDB,
    EducationCreateRequest,
    EducationUpdateDB,
    EducationUpdateRequest,
    InstituteCreateDB,
    InstituteCreateRequest,
    InstituteUpdateDB,
    InstituteUpdateRequest,
)
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_education_institute(params: InstituteCreateRequest):
    """
    Creates a new education institute in the database.

    Args:
        params: A `InstituteCreateRequest` object containing the education institute's information.

    Returns:
        A dictionary containing the newly created education institute's information.

    Raises:
        HTTPException: If a education institute with the same name already exists.
    """

    education_institute = params.model_dump(exclude_none=True)

    education_institute_exists = await core_service.read_one(Collections.EDUCATION_INSTITUTES, data_filter={'name': params.name}, options={'_id': 1})

    if education_institute_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_ALREADY_EXISTS)

    education_institute_to_create = InstituteCreateDB(**education_institute)

    await core_service.create_one(Collections.EDUCATION_INSTITUTES, education_institute_to_create.model_dump())

    return {'message': 'Education institute created successfully!'}


async def create_education_institute_batch(params: list[InstituteCreateRequest]):
    """
    Creates a batch of education institutes objects in the database.

    Args:
        params: A list of InstituteCreateRequest objects representing the institutes to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_institutes = [institute.model_dump() for institute in params]
    institutes = json_utils.filter_duplicates(total_institutes)
    create_institutes = [InstituteCreateDB(**institute).model_dump() for institute in institutes]

    update_queries = [core_service.update_query(data_filter=institute, update={'$set': institute}, upsert=True) for institute in create_institutes]

    await core_service.bulk_write(Collections.EDUCATION_INSTITUTES, update_queries)

    return {'message': 'Education institutes created successfully!'}


async def get_all_education_institutes() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all education institutes from the database.

    Returns:
        A dictionary containing education institute documents.
    """
    return await core_service.read_many(Collections.EDUCATION_INSTITUTES, data_filter={'is_deleted': False}, options=constants.EDUCATION_DATA_FIELDS, sort={'name': 1})


async def get_all_education_institutes_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of education institute data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by education institute name.

    Returns:
        list[dict[str, Any]]: A list of education institute data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}, 'is_deleted': False}}, {'$sort': {'name': 1}}, {'$project': constants.EDUCATION_DATA_FIELDS}]
        if search_query
        else [{'$match': {'is_deleted': False}}, {'$sort': {'name': 1}}, {'$project': constants.EDUCATION_DATA_FIELDS}]
    )

    return await core_service.query_read(collection_name=Collections.EDUCATION_INSTITUTES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_education_institute(institute_id: str, params: InstituteUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing education institute in the database.

    Args:
        institute_id: The id of the education institute to be updated.
        params: A `InstituteUpdateRequest` object containing the education institute's information.

    Returns:
        A dictionary containing the updated education institute's information.

    Raises:
        HTTPException: If the education institute does not exist.
    """

    education_institute_exists = await core_service.read_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': institute_id}, options={'_id': 1})

    if not education_institute_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND)

    updated_education_institute = InstituteUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': institute_id}, update={'$set': updated_education_institute})


async def delete_education_institute(institute_id: str):
    """
    Deletes an existing education institute from the database.

    Args:
        institute_id: The id of the education institute to be deleted.
    """
    education_institute_exists = await core_service.read_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': institute_id}, options={'_id': 1})

    if not education_institute_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND)

    await core_service.delete_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': institute_id})

    return {'message': 'Education institute deleted successfully!'}


async def create_education(params: EducationCreateRequest):
    """
    Creates a new education  in the database.

    Args:
        params: A `EducationCreateRequest` object containing the education's information.

    Returns:
        A dictionary containing the newly created education's information.

    Raises:
        HTTPException: If a education  with the same name already exists.
    """

    education = params.model_dump(exclude_none=True)

    education_exists = await core_service.read_one(Collections.EDUCATION, data_filter={'degree': params.degree}, options={'_id': 1})

    if education_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EDUCATION_ALREADY_EXISTS)

    education_to_create = EducationCreateDB(**education)
    await core_service.create_one(Collections.EDUCATION, education_to_create.model_dump())

    return {'message': 'Education created successfully!'}


async def create_education_batch(params: list[EducationCreateRequest]):
    """
    Creates a batch of education objects in the database.

    Args:
        params: A list of EducationCreateRequest objects representing the educations to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_educations = [education.model_dump() for education in params]
    educations = json_utils.filter_duplicates(total_educations)
    create_educations = [EducationCreateDB(**education).model_dump() for education in educations]

    update_queries = [core_service.update_query(data_filter=education, update={'$set': education}, upsert=True) for education in create_educations]

    await core_service.bulk_write(Collections.EDUCATION, update_queries)

    return {'message': 'Education created successfully!'}


async def get_all_education() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all education from the database.

    Returns:
        A dictionary containing education documents.
    """
    return await core_service.read_many(Collections.EDUCATION, data_filter={'is_deleted': False}, options=constants.EDUCATION_DATA_FIELDS, sort={'name': 1})


async def get_all_education_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of education data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by education name.

    Returns:
        list[dict[str, Any]]: A list of education data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.EDUCATION_DATA_FIELDS}]
        if search_query
        else [{'$sort': {'name': 1}}, {'$project': constants.EDUCATION_DATA_FIELDS}]
    )

    return await core_service.query_read(collection_name=Collections.EDUCATION, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_education(education_id: str, params: EducationUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing education  in the database.

    Args:
        education_id: The id of the education to be updated.
        params: A `EducationUpdateRequest` object containing the education's information.

    Returns:
        A dictionary containing the updated education's information.

    Raises:
        HTTPException: If the education  does not exist.
    """

    education_exists = await core_service.read_one(Collections.EDUCATION, data_filter={'_id': education_id}, options={'_id': 1})

    if not education_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND)

    updated_education = EducationUpdateDB(degree=params.degree).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.EDUCATION, data_filter={'_id': education_id}, update={'$set': updated_education})


async def delete_education(education_id: str):
    """
    Deletes an existing education from the database.

    Args:
        education_id: The id of the education to be deleted.
    """
    education_exists = await core_service.read_one(Collections.EDUCATION, data_filter={'_id': education_id}, options={'_id': 1})

    if not education_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND)

    await core_service.delete_one(Collections.EDUCATION, data_filter={'_id': education_id})

    return {'message': 'Education deleted successfully!'}


async def remove_other_education_institute(institute_ids: list[str]) -> list[str]:
    """
    Removes the 'Other' education institute from the list of institute IDs.

    Args:
        institute_ids (list[str]): A list of institute IDs.

    Returns:
        list[str]: A list of institute IDs with the 'Other' education institute removed.
    """
    # Find the 'Other' education institute
    other_institute = await core_service.read_one(Collections.EDUCATION_INSTITUTES, data_filter={'name': 'Other'})

    # Convert the list of institute IDs to a set to remove duplicates
    set_of_institutes = set(institute_ids)

    # Convert the set back to a list
    institute_ids = list(set_of_institutes)

    # If the 'Other' education institute is found
    if other_institute:
        other_institute_id = other_institute['_id']

        # If the 'Other' institute ID is in the list of institute IDs, remove it
        if other_institute_id in institute_ids:
            institute_ids.remove(other_institute_id)
    return institute_ids
