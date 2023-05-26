from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.location import (
    CityBatchCreateRequest,
    CityCreateRequest,
    CityUpdateRequest,
    CountryBatchCreateRequest,
    CountryCreateRequest,
    CountryUpdateRequest,
    StateBatchCreateRequest,
    StateCreateRequest,
    StateUpdateRequest,
)
from app.server.services import location
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/static/country', summary='Creates a new country')
async def create_country(params: CountryCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.create_country(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/static/batch-country', summary='Creates a new batch of countries')
async def create_country_batch(params: CountryBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data_to_return: list[dict[str, Any]] = []
    for country in params.countries:
        data = await location.create_country(country)
        data_to_return.append(data)
    return {'data': data_to_return, 'status': 'SUCCESS'}


@router.get('/static/country', summary='Gets all countries')
async def get_all_countries() -> list[dict[str, Any]]:
    return await location.get_all_countries()


@router.put('/static/country', summary='Updates a country')
async def update_country(params: CountryUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.update_country(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/static/country/{country_id}', summary='Deletes a country')
async def delete_country(country_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    await location.delete_country(country_id)
    return {'status': 'SUCCESS'}


@router.post('/static/state', summary='Creates a new state')
async def create_state(params: StateCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.create_state(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/static/batch-state', summary='Creates a new batch of states')
async def create_state_batch(params: StateBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data_to_return: list[dict[str, Any]] = []
    for state in params.states:
        data = await location.create_state(state)
        data_to_return.append(data)
    return {'data': data_to_return, 'status': 'SUCCESS'}


@router.get('/static/state/{country_id}', summary='Gets all states')
async def get_all_states(country_id: str) -> list[dict[str, Any]]:
    return await location.get_all_states_of_a_country(country_id)


@router.put('/static/state', summary='Updates a state')
async def update_state(params: StateUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.update_state(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/static/state/{state_id}', summary='Deletes a state')
async def delete_state(state_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    await location.delete_state(state_id)
    return {'status': 'SUCCESS'}


@router.post('/static/city', summary='Creates a new city')
async def create_city(params: CityCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.create_city(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/static/batch-city', summary='Creates a new batch of cities')
async def create_city_batch(params: CityBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data_to_return: list[dict[str, Any]] = []
    for city in params.cities:
        data = await location.create_city(city)
        data_to_return.append(data)
    return {'data': data_to_return, 'status': 'SUCCESS'}


@router.put('/static/city', summary='Updates a city')
async def update_city(params: CityUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.update_city(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/static/city/{city_id}', summary='Deletes a city')
async def delete_city(city_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    await location.delete_city(city_id)
    return {'status': 'SUCCESS'}
