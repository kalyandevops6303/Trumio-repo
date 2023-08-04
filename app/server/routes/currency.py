from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.currency import CurrencyCreateRequest, CurrencyUpdateRequest
from app.server.services import currency
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/currency/create', summary='Creates a new currency')
async def create_currency(params: CurrencyCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await currency.create_currency(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/currency/batch-create', summary='Crateas a batch of currencys')
async def create_lanuage_batch(params: list[CurrencyCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await currency.create_currency_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/currency/all', summary='Gets all currencies')
async def get_all_currency() -> dict[str, Any]:
    data = await currency.get_all_currency()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/currency/paginated', summary='Gets all currencies in paginated form')
async def get_currency_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await currency.get_all_currency_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/currency/update/{currency_id}', summary='Updates a currency')
async def update_currency(currency_id: str, params: CurrencyUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await currency.update_currency(currency_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/currency/delete/{currency_id}', summary='Deletes a currency')
async def delete_currency(currency_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await currency.delete_currency(currency_id)
    return {'status': 'SUCCESS', 'data': data}
