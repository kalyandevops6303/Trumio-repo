from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.currency import CurrencyCreateDB, CurrencyCreateRequest, CurrencyUpdateDB, CurrencyUpdateRequest
from app.server.static import localization
from app.server.static.collections import Collections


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

    currency = params.dict(exclude_none=True)

    currency_exists = await core_service.read_one(Collections.CURRENCY, data_filter={'name': params.name})

    if currency_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_CURRENCY_EXISTS)

    currency = CurrencyCreateDB(**currency)

    await core_service.create_one(Collections.CURRENCY, currency)

    return {'message': 'Currency created successfully!'}


async def create_currency_batch(params: list[CurrencyCreateRequest]):
    """
    Creates a batch of currency objects in the database.

    Args:
        params: A list of CurrencyCreateRequest objects representing the currencys to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    currencys_name_params = list({currency.code for currency in params})
    currencys_exists = await core_service.read_many(Collections.CURRENCY, data_filter={'code': {'$in': currencys_name_params}})
    currencys_exists = [currency['code'] for currency in currencys_exists]
    currencys = [currency for currency in params if currency.code not in currencys_exists]
    # remove duplicate entries present in the request
    currencys_to_create = []
    if len(currencys_name_params) < len(params):
        currencys_name = []
        for currency in currencys:
            currency = currency.dict()
            if currency['code'] not in currencys_name:
                currencys_to_create.append(currency)
                currencys_name.append(currency['code'])
    else:
        currencys_to_create = [currency.dict() for currency in currencys]

    create_currencys = [CurrencyCreateDB(**currency).dict() for currency in currencys_to_create]

    await core_service.create_many(Collections.CURRENCY, create_currencys)

    return {'message': 'Currency batch created successfully!'}


async def get_all_currency() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.CURRENCY, data_filter={}, options={'_id': 1, 'name': 1, 'code': 1})


async def update_currency(params: CurrencyUpdateRequest) -> dict[str, Any]:
    """
    Updates a currency in the database.

    Args:
        params: A `CurrencyUpdateRequest` object containing the currency's information.

    Returns:
        A dictionary containing the updated currency's information.

    Raises:
        HTTPException: If a currency with the same name does not exist.
    """

    currency = params.dict(exclude_none=True)

    currency_exists = await core_service.read_one(Collections.CURRENCY, data_filter={'_id': params.id})

    if not currency_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CURRENCY_NOT_FOUND)

    to_update = params.dict(exclude_none=True)
    del to_update['id']
    currency = CurrencyUpdateDB(**to_update).dict(exclude_none=True)

    return await core_service.update_one(Collections.CURRENCY, data_filter={'_id': params.id}, update={'$set': currency})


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
