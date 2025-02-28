from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.team_services import ServiceCreateDB, ServiceCreateRequest, ServiceUpdateDB, ServiceUpdateRequest
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_service(params: ServiceUpdateRequest):
    """
    Creates a new service in the database.

    Args:
        params: A `ServiceUpdateRequest` object containing the service's information.

    Returns:
        A dictionary containing the newly created service's information.

    Raises:
        HTTPException: If a service with the same name already exists.
    """

    service = params.model_dump(exclude_none=True)

    service_exists = await core_service.read_one(Collections.SERVICES, data_filter={'name': params.name})

    if service_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_SERVICE_EXISTS)

    service = ServiceCreateDB(**service)

    await core_service.create_one(Collections.SERVICES, service.model_dump())

    return {'message': 'service created successfully!'}


async def create_service_batch(params: list[ServiceUpdateRequest]):
    """
    Creates a batch of service objects in the database.

    Args:
        params: A list of ServiceUpdateRequest objects representing the services to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_services = [service.model_dump() for service in params]
    services = json_utils.filter_duplicates(total_services)
    create_talent_roles = [ServiceCreateDB(**service).model_dump() for service in services]

    update_queries = [core_service.update_query(data_filter=service, update={'$set': service}, upsert=True) for service in create_talent_roles]

    await core_service.bulk_write(Collections.SERVICES, update_queries)

    return {'message': 'Project service batch created successfully!'}


async def get_all_service() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.SERVICES, data_filter={'is_deleted': False}, sort={'name': 1}, options=constants.TEAM_SERVICES_FIELDS)


async def get_all_service_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of service data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by service name.

    Returns:
        list[dict[str, Any]]: A list of service data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.TEAM_SERVICES_FIELDS}]
        if search_query
        else [{'$sort': {'name': 1}}, {'$project': constants.TEAM_SERVICES_FIELDS}]
    )
    return await core_service.query_read(collection_name=Collections.SERVICES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_service(service_id: str, params: ServiceCreateRequest) -> dict[str, Any]:
    """
    Updates an service in the database.

    Args:
        service_id: A string representing the id of the service to update.
        params: A `ServiceCreateRequest` object containing the service's information.

    Returns:
        A dictionary containing the updated service's information.

    Raises:
        HTTPException: If a service with the same name does not exist.
    """

    service = params.model_dump(exclude_none=True)

    service_exists = await core_service.read_one(Collections.SERVICES, data_filter={'_id': service_id})

    if not service_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SERVICE_NOT_FOUND)

    service = ServiceUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.SERVICES, data_filter={'_id': service_id}, update={'$set': service})


async def delete_service(service_id: str):
    """
    Asynchronously deletes an service from the database.

    Args:
        service_id (str): A string representing the id of the service to delete.

    Returns:
        Awaitable: An awaitable that resolves when the operation is complete.
    """
    await core_service.delete_one(Collections.SERVICES, data_filter={'_id': service_id})

    return {'message': 'service deleted successfully!'}
