from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.currency import CurrencyCreateDB, CurrencyCreateRequest, CurrencyUpdateDB, CurrencyUpdateRequest
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_currency(params: CurrencyCreateRequest):
    """
    Creates a new currency in the database.

    Args:
        params: A `CurrencyCreateRequest` object containing the currency's information.

    Returns:
        A dictionary containing the newly created currency's information.

    Raises:
        HTTPException: If a currency with the same name already exists.
    """

    currency = params.model_dump(exclude_none=True)

    currency_exists = await core_service.read_one(Collections.CURRENCY, data_filter={'name': params.name})

    if currency_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_CURRENCY_EXISTS)

    currency = CurrencyCreateDB(**currency)

    await core_service.create_one(Collections.CURRENCY, currency.model_dump())

    return {'message': 'Currency created successfully!'}


async def create_currency_batch(params: list[CurrencyCreateRequest]):
    """
    Creates a batch of currency objects in the database.

    Args:
        params: A list of CurrencyCreateRequest objects representing the currencys to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_currencies = [currency.model_dump() for currency in params]
    currrencies = json_utils.filter_duplicates(total_currencies)
    create_talent_roles = [CurrencyCreateDB(**currency).model_dump() for currency in currrencies]

    update_queries = [core_service.update_query(data_filter=currency, update={'$set': currency}, upsert=True) for currency in create_talent_roles]

    await core_service.bulk_write(Collections.CURRENCY, update_queries)

    return {'message': 'Currency batch created successfully!'}


async def get_all_currency() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.CURRENCY, data_filter={'is_deleted': False}, sort={'name': 1}, options=constants.CURRENCY_DATA_FIELDS)


async def get_all_currency_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of currency data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by currency name.

    Returns:
        list[dict[str, Any]]: A list of currency data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [
            {'$match': {'$or': [{'name': {'$regex': search_query, '$options': 'i'}}, {'code': {'$regex': search_query, '$options': 'i'}}]}},
            {'$sort': {'name': 1}},
            {'$project': constants.CURRENCY_DATA_FIELDS},
        ]
        if search_query
        else [{'$sort': {'name': 1}}, {'$project': constants.CURRENCY_DATA_FIELDS}]
    )

    return await core_service.query_read(collection_name=Collections.CURRENCY, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_currency(currency_id: str, params: CurrencyUpdateRequest) -> dict[str, Any]:
    """
    Updates a currency in the database.

    Args:
        currency_id (str): A string representing the id of the currency to update.
        params: A `CurrencyUpdateRequest` object containing the currency's information.

    Returns:
        A dictionary containing the updated currency's information.

    Raises:
        HTTPException: If a currency with the same name does not exist.
    """

    currency = params.model_dump(exclude_none=True)

    currency_exists = await core_service.read_one(Collections.CURRENCY, data_filter={'_id': currency_id})

    if not currency_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CURRENCY_NOT_FOUND)

    to_update = params.model_dump(exclude_none=True)
    del to_update['id']
    currency = CurrencyUpdateDB(**to_update).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.CURRENCY, data_filter={'_id': currency_id}, update={'$set': currency})


async def delete_currency(currency_id: str):
    """
    Asynchronously deletes a currency from the database.

    Args:
        currency_id (str): A string representing the id of the currency to delete.

    Returns:
        Awaitable: An awaitable that resolves when the operation is complete.
    """
    await core_service.delete_one(Collections.CURRENCY, data_filter={'_id': currency_id})

    return {'message': 'Currency deleted successfully!'}
