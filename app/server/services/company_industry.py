from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.company_industry import CompanyIndustryCreateDB, CompanyIndustryCreateRequest, CompanyIndustryUpdateDB, CompanyIndustryUpdateRequest
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_industry(params: CompanyIndustryCreateRequest):
    """
    Creates a new industry in the database.

    Args:
        params: A `CompanyIndustryCreateRequest` object containing the industry's information.

    Returns:
        A dictionary containing the newly created industry's information.

    Raises:
        HTTPException: If a industry with the same name already exists.
    """

    industry = params.model_dump(exclude_none=True)

    industry_exists = await core_service.read_one(Collections.COMPANY_INDUSTRIES, data_filter={'industry': params.name})

    if industry_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INDUSTRY_EXISTS)

    industry = CompanyIndustryCreateDB(**industry)

    await core_service.create_one(Collections.COMPANY_INDUSTRIES, industry.model_dump())

    return {'message': 'Industry created successfully!'}


async def create_industry_batch(params: list[CompanyIndustryCreateRequest]):
    """
    Creates a batch of industry objects in the database.

    Args:
        params: A list of CompanyIndustryCreateRequest objects representing the industries to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_industries = [industry.model_dump() for industry in params]
    industries = json_utils.filter_duplicates(total_industries)
    create_industries = [CompanyIndustryCreateDB(**industry).model_dump() for industry in industries]

    update_queries = [core_service.update_query(data_filter=industry, update={'$set': industry}, upsert=True) for industry in create_industries]

    await core_service.bulk_write(Collections.COMPANY_INDUSTRIES, update_queries)

    return {'message': 'Industry batch created successfully!'}


async def get_all_industry() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.COMPANY_INDUSTRIES, data_filter={'is_deleted': False}, sort={'name': 1}, options=constants.INDUSTRY_DATA_FIELDS)


async def get_all_industry_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of industry data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by industry name.

    Returns:
        list[dict[str, Any]]: A list of industry data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.INDUSTRY_DATA_FIELDS}]
        if search_query
        else [{'$sort': {'name': 1}}, {'$project': constants.INDUSTRY_DATA_FIELDS}]
    )

    return await core_service.query_read(collection_name=Collections.COMPANY_INDUSTRIES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_industry(industry_id: str, params: CompanyIndustryUpdateRequest) -> dict[str, Any]:
    """
    Updates a industry in the database.

    Args:
        industry_id: A string representing the id of the industry to update.
        params: A `CompanyIndustryUpdateRequest` object containing the industry's information.

    Returns:
        A dictionary containing the updated industry's information.

    Raises:
        HTTPException: If a industry with the same name does not exist.
    """

    industry = params.model_dump(exclude_none=True)

    industry_exists = await core_service.read_one(Collections.COMPANY_INDUSTRIES, data_filter={'_id': industry_id})

    if not industry_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INDUSTRY_NOT_FOUND)

    industry = CompanyIndustryUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.COMPANY_INDUSTRIES, data_filter={'_id': industry_id}, update={'$set': industry})


async def delete_industry(industry_id: str):
    """
    Asynchronously deletes a industry from the database.

    Args:
        industry_id (str): A string representing the id of the industry to delete.

    Returns:
        Awaitable: An awaitable that resolves when the operation is complete.
    """
    await core_service.delete_one(Collections.COMPANY_INDUSTRIES, data_filter={'_id': industry_id})

    return {'message': 'Industry deleted successfully!'}
