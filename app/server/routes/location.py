from typing import Any, Optional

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


@router.post('/country', summary='Creates a new country')
async def create_country(params: CountryCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.create_country(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/batch-country', summary='Creates a new batch of countries')
async def create_country_batch(params: CountryBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    countries = params.countries
    data = await location.create_country_batch(countries)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/country', summary='Gets all countries')
async def get_all_countries() -> dict[str, Any]:
    data = await location.get_all_countries()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/country/paginated', summary='Gets all countries in paginated form')
async def get_all_countries_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await location.get_all_countries_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/country/{country_name}', summary='Gets a country by its name')
async def get_country_by_name(country_name: str) -> dict[str, Any]:
    data = await location.get_country_by_name(country_name)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/country/{country_id}', summary='Updates a country')
async def update_country(country_id: str, params: CountryUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.update_country(country_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/country/{country_id}', summary='Deletes a country')
async def delete_country(country_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.delete_country(country_id)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/state', summary='Creates a new state')
async def create_state(params: StateCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.create_state(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/batch-state', summary='Creates a new batch of states')
async def create_state_batch(params: StateBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.create_state_batch(params.states)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/state-by-id/{country_id}', summary='Gets all states in a country')
async def get_all_states(country_id: str) -> dict[str, Any]:
    data = await location.get_all_states_of_a_country(country_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/state-by-id/paginated/{country_id}', summary='Gets all states in a country in paginated form')
async def get_all_states_of_a_country_paginated(country_id: str, page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await location.get_all_states_of_a_country_paginated(country_id=country_id, page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/state-by-name/{country_name}/{state_name}', summary='Gets a state by its name')
async def get_state_by_name(country_name: str, state_name: str) -> dict[str, Any]:
    data = await location.get_state_by_name(country_name, state_name)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/state/{state_id}', summary='Updates a state')
async def update_state(state_id: str, params: StateUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.update_state(state_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/state/{state_id}', summary='Deletes a state')
async def delete_state(state_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.delete_state(state_id)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/city', summary='Creates a new city')
async def create_city(params: CityCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = data = await location.create_city(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/batch-city', summary='Creates a new batch of cities')
async def create_city_batch(params: CityBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.create_city_batch(params.cities)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/city/{state_id}', summary='Gets all cities in a state')
async def get_all_cities(state_id: str) -> dict[str, Any]:
    data = await location.get_all_cities_of_a_state(state_id)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/city/paginated/{state_id}', summary='Gets all cities in a state in paginated form')
async def get_all_cities_of_a_state_paginated(state_id: str, page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await location.get_all_cities_of_a_state_paginated(state_id=state_id, page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/city/{country_name}/{state_name}/{city_name}', summary='Gets a city by its country and state')
async def get_city_by_name(country_name: str, state_name: str, city_name: str) -> dict[str, Any]:
    data = await location.get_city_by_name(country_name, state_name, city_name)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/city/{city_id}', summary='Updates a city')
async def update_city(city_id: str, params: CityUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.update_city(city_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/city-by-id/{city_id}', summary='Deletes a city')
async def delete_city(city_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await location.delete_city(city_id)
    return {'status': 'SUCCESS', 'data': data}
