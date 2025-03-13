from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.dispute_type import DisputeTypeCreateDB, DisputeTypeCreateRequest, DisputeTypeUpdateDB, DisputeTypeUpdateRequest
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_dispute_type(params: DisputeTypeUpdateRequest):
    """
    Creates a new dispute_type in the database.

    Args:
        params: A `DisputeTypeUpdateRequest` object containing the dispute_type's information.

    Returns:
        A dictionary containing the newly created dispute_type's information.

    Raises:
        HTTPException: If a dispute_type with the same name already exists.
    """

    dispute_type = params.model_dump(exclude_none=True)

    dispute_type_exists = await core_service.read_one(Collections.DISPUTE_TYPE, data_filter={'name': params.name})

    if dispute_type_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_DISPUTE_TYPE_EXISTS)

    dispute_type = DisputeTypeCreateDB(**dispute_type)

    await core_service.create_one(Collections.DISPUTE_TYPE, dispute_type.model_dump())

    return {'message': 'dispute_type created successfully!'}


async def create_dispute_type_batch(params: list[DisputeTypeUpdateRequest]):
    """
    Creates a batch of dispute_type objects in the database.

    Args:
        params: A list of DisputeTypeUpdateRequest objects representing the dispute_types to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_dispute_types = [dispute_type.model_dump() for dispute_type in params]
    dispute_types = json_utils.filter_duplicates(total_dispute_types)
    create_dispute_types = [DisputeTypeCreateDB(**dispute_type).model_dump() for dispute_type in dispute_types]

    update_queries = [core_service.update_query(data_filter=dispute_type, update={'$set': dispute_type}, upsert=True) for dispute_type in create_dispute_types]

    await core_service.bulk_write(Collections.DISPUTE_TYPE, update_queries)

    return {'message': 'Dispute Type batch created successfully!'}


async def get_all_dispute_type() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.DISPUTE_TYPE, data_filter={'is_deleted': False}, sort={'name': 1}, options=constants.TEAM_SERVICES_FIELDS)


async def get_all_dispute_type_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of dispute_type data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by dispute_type name.

    Returns:
        list[dict[str, Any]]: A list of dispute_type data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.TEAM_SERVICES_FIELDS}]
        if search_query
        else [{'$sort': {'name': 1}}, {'$project': constants.TEAM_SERVICES_FIELDS}]
    )
    return await core_service.query_read(collection_name=Collections.DISPUTE_TYPE, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_dispute_type(dispute_type_id: str, params: DisputeTypeCreateRequest) -> dict[str, Any]:
    """
    Updates an dispute_type in the database.

    Args:
        dispute_type_id: A string representing the id of the dispute_type to update.
        params: A `DisputeTypeCreateRequest` object containing the dispute_type's information.

    Returns:
        A dictionary containing the updated dispute_type's information.

    Raises:
        HTTPException: If a dispute_type with the same name does not exist.
    """

    dispute_type = params.model_dump(exclude_none=True)

    dispute_type_exists = await core_service.read_one(Collections.DISPUTE_TYPE, data_filter={'_id': dispute_type_id})

    if not dispute_type_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_DISPUTE_TYPE_NOT_FOUND)

    dispute_type = DisputeTypeUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.DISPUTE_TYPE, data_filter={'_id': dispute_type_id}, update={'$set': dispute_type})


async def delete_dispute_type(dispute_type_id: str):
    """
    Asynchronously deletes an dispute_type from the database.

    Args:
        dispute_type_id (str): A string representing the id of the dispute_type to delete.

    Returns:
        Awaitable: An awaitable that resolves when the operation is complete.
    """
    await core_service.delete_one(Collections.DISPUTE_TYPE, data_filter={'_id': dispute_type_id})

    return {'message': 'dispute_type deleted successfully!'}
