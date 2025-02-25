from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.static_role import CreateRoleDB, CreateRoleRequest, UpdateRoleDB, UpdateRoleRequest
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_talent_role(params: CreateRoleRequest):
    """
    Creates a new talent role in the database.

    Args:
        params: A `CreateRoleRequest` object containing the talent role's information.

    Returns:
        A dictionary containing the newly created talent role's information.

    Raises:
        HTTPException: If a talent role with the same name already exists.
    """

    talent_role = params.model_dump(exclude_none=True)

    talent_role_exists = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'name': params.name}, options={'_id': 1})

    if talent_role_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_TALENT_ROLE_EXISTS)

    talent_role = CreateRoleDB(**talent_role)

    await core_service.create_one(Collections.TALENT_ROLES, talent_role.model_dump())

    return {'message': 'Talent role created successfully!'}


async def create_talent_role_batch(params: list[CreateRoleRequest]):
    """
    Creates a new batch of talent roles in the database.

    Args:
        params: A list of `CreateRoleRequest` objects containing the talent role's information.

    Returns:
        A dictionary containing the newly created talent role's information.
    """

    total_roles = [role.model_dump() for role in params]
    roles = json_utils.filter_duplicates(total_roles)
    create_talent_roles = [CreateRoleDB(**talent_role).model_dump() for talent_role in roles]

    update_queries = [core_service.update_query(data_filter=role, update={'$set': role}, upsert=True) for role in create_talent_roles]

    await core_service.bulk_write(Collections.TALENT_ROLES, update_queries)

    return {'message': 'Talent roles created successfully!'}


async def get_all_talent_roles() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.TALENT_ROLES, data_filter={'is_deleted': False}, options=constants.ROLE_DATA_FIELDS, sort={'name': 1})


async def get_all_talent_roles_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of roles data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by roles name.

    Returns:
        list[dict[str, Any]]: A list of roles data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}, 'is_deleted': False}}, {'$project': constants.ROLE_DATA_FIELDS}, {'$sort': {'name': 1}}]
        if search_query
        else [{'$match': {'is_deleted': False}}, {'$project': constants.ROLE_DATA_FIELDS}, {'$sort': {'name': 1}}]
    )
    return await core_service.query_read(collection_name=Collections.TALENT_ROLES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_talent_role(talent_role_id: str, params: UpdateRoleRequest) -> dict[str, Any]:
    """
    Updates a talent role in the database.

    Args:]
        talent_role_id: A string representing the id of the talent role to update.
        params: A `UpdateRoleRequest` object containing the talent role's information.

    Returns:
        A dictionary containing the updated talent role's information.

    Raises:
        HTTPException: If a talent role with the same name does not exist.
    """
    talent_role_exists = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': talent_role_id})

    if not talent_role_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_TALENT_ROLE_NOT_FOUND)

    talent_role = UpdateRoleDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.TALENT_ROLES, data_filter={'_id': params.id}, update={'$set': talent_role})


async def delete_talent_role(talent_role_id: str) -> dict[str, Any]:
    """
    Deletes a talent role in the database.

    Args:
        params: A `UpdateRoleRequest` object containing the talent role's information.

    Returns:
        A dictionary containing the deleted talent role's information.

    Raises:
        HTTPException: If a talent role with the same name does not exist.
    """
    talent_role_exists = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': talent_role_id}, options={'_id': 1})

    if not talent_role_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_TALENT_ROLE_NOT_FOUND)

    await core_service.delete_one(Collections.TALENT_ROLES, data_filter={'_id': talent_role_id})

    return {'message': 'Role deleted successfully'}
