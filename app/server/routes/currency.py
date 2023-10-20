from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.currency import CurrencyCreateRequest, CurrencyUpdateRequest
from app.server.services import currency
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/currency/create', summary='Creates a new currency')
async def create_currency(params: CurrencyCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new currency.

    Args:
    - params: The request parameters for creating the currency.
    - _token: The authentication token for the user.

    Returns:
    - A dictionary containing the status and data of the created currency.
    """
    data = await currency.create_currency(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/currency/batch-create', summary='Crateas a batch of currencys')
async def create_lanuage_batch(params: list[CurrencyCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a batch of currencies.

    Args:
        params (list[CurrencyCreateRequest]): A list of CurrencyCreateRequest objects containing the currency information.
        _token (Any): An optional token for authentication.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the created currencies.
    """
    data = await currency.create_currency_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/currency/all', summary='Gets all currencies')
async def get_all_currency() -> dict[str, Any]:
    """
    Gets all currencies.

    Returns:
        dict[str, Any]: The dictionary containing the data and status of the operation.
    """
    data = await currency.get_all_currency()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/currency/paginated', summary='Gets all currencies in paginated form')
async def get_currency_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all currencies in paginated form.

    Args:
        page (int): The page number to retrieve (default is 1).
        page_size (int): The number of currencies to retrieve per page (default is 10).
        search_query (Optional[str]): An optional search query to filter currencies (default is None).

    Returns:
        dict[str, Any]: A dictionary containing the retrieved currencies and the status of the operation.
    """
    data = await currency.get_all_currency_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/currency/update/{currency_id}', summary='Updates a currency')
async def update_currency(currency_id: str, params: CurrencyUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Updates a currency.

    Args:
        currency_id (str): The ID of the currency to update.
        params (CurrencyUpdateRequest): The updated currency information.
        _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the updated currency data and its status.
    """
    data = await currency.update_currency(currency_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/currency/delete/{currency_id}', summary='Deletes a currency')
async def delete_currency(currency_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Deletes a currency.

    Parameters:
        currency_id (str): The ID of the currency to delete.
        _token (Depends): The JWT authentication token. Defaults to JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]).

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the deletion operation.
    """
    data = await currency.delete_currency(currency_id)
    return {'status': 'SUCCESS', 'data': data}
