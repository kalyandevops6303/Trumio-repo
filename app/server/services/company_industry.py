from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.company_industry import CompanyIndustryCreateDB, CompanyIndustryCreateRequest, CompanyIndustryUpdateDB, CompanyIndustryUpdateRequest
from app.server.static import localization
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

    industry = params.dict(exclude_none=True)

    industry_exists = await core_service.read_one(Collections.COMPANY_INDUSTRIES, data_filter={'industry': params.industry})

    if industry_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INDUSTRY_EXISTS)

    industry = CompanyIndustryCreateDB(**industry)

    await core_service.create_one(Collections.COMPANY_INDUSTRIES, industry)

    return {'message': 'Industry created successfully!'}


async def create_industry_batch(params: list[CompanyIndustryCreateRequest]):
    """
    Creates a batch of industry objects in the database.

    Args:
        params: A list of CompanyIndustryCreateRequest objects representing the industries to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_industries = [industry.dict() for industry in params]
    industries = json_utils.filter_duplicates(total_industries)
    create_industries = [CompanyIndustryCreateDB(**industry).dict() for industry in industries]

    update_queries = [core_service.update_query(data_filter=industry, update={'$set': industry}, upsert=True) for industry in create_industries]

    await core_service.bulk_write(Collections.COMPANY_INDUSTRIES, update_queries)

    return {'message': 'Industry batch created successfully!'}


async def get_all_industry() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.COMPANY_INDUSTRIES, data_filter={}, options={'_id': 1, 'industry': 1})


async def update_industry(params: CompanyIndustryUpdateRequest) -> dict[str, Any]:
    """
    Updates a industry in the database.

    Args:
        params: A `CompanyIndustryUpdateRequest` object containing the industry's information.

    Returns:
        A dictionary containing the updated industry's information.

    Raises:
        HTTPException: If a industry with the same name does not exist.
    """

    industry = params.dict(exclude_none=True)

    industry_exists = await core_service.read_one(Collections.COMPANY_INDUSTRIES, data_filter={'_id': params.id})

    if not industry_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INDUSTRY_NOT_FOUND)

    industry = CompanyIndustryUpdateDB(industry=params.industry).dict(exclude_none=True)

    return await core_service.update_one(Collections.COMPANY_INDUSTRIES, data_filter={'_id': params.id}, update={'$set': industry})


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
