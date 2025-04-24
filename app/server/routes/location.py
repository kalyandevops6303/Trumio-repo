from typing import Any, Optional

from fastapi import APIRouter

from app.response_schemas import location_data
from app.server.services import location

router = APIRouter()


# @router.post('/country', summary='Creates a new country', deprecated=True)
# async def create_country(params: CountryCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new country.

#     Args:
#         params (CountryCreateRequest): The parameters for creating a new country.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token.

#     Returns:
#         dict[str, Any]: A dictionary containing the status and data of the created country.
#     """
#     data = await location.create_country(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/batch-country', summary='Creates a new batch of countries', deprecated=True)
# async def create_country_batch(params: CountryBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new batch of countries.

#     Args:
#         params (CountryBatchCreateRequest): The batch of countries to create.
#         _token (Depends): The authentication token. Defaults to JWTAuthUser with roles Talent, Client, and Super Admin.

#     Returns:
#         dict[str, Any]: A dictionary containing the status and data of the operation.
#     """
#     countries = params.countries
#     data = await location.create_country_batch(countries)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/country', summary='Gets all countries', deprecated=True)
# async def get_all_countries() -> dict[str, Any]:
#     """
#     Gets all countries.

#     Returns:
#         dict[str, Any]: A dictionary containing the data and status of the request.
#     """
#     data = await location.get_all_countries()
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/country/paginated', summary='Gets all countries in paginated form', responses=location_data.json_response_schemas['country_paginated_response_schema.json'])
async def get_all_countries_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all countries in paginated form.

    Args:
        page (int): The page number to retrieve (default=1).
        page_size (int): The number of items per page (default=10).
        search_query (Optional[str]): The search query to filter countries (default=None).

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the request.
    """
    data = await location.get_all_countries_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.get('/country/{country_name}', summary='Gets a country by its name', deprecated=True)
# async def get_country_by_name(country_name: str) -> dict[str, Any]:
#     """
#     Gets a country by its name.

#     Args:
#         country_name (str): The name of the country.

#     Returns:
#         dict[str, Any]: A dictionary containing the data of the country and its status.
#     """
#     data = await location.get_country_by_name(country_name)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.put('/country/{country_id}', summary='Updates a country', deprecated=True)
# async def update_country(country_id: str, params: CountryUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Updates a country.

#     Args:
#         country_id (str): The ID of the country to update.
#         params (CountryUpdateRequest): The updated information for the country.
#         _token: (Depends): The authentication token for the user making the request.

#     Returns:
#         dict[str, Any]: A dictionary containing the updated country data and the status of the update.
#     """
#     data = await location.update_country(country_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/country/{country_id}', summary='Deletes a country', deprecated=True)
# async def delete_country(country_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Deletes a country.

#     Args:
#         country_id (str): The ID of the country to be deleted.
#         _token (Depends): The JWT authentication token for the user. Defaults to JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]).

#     Returns:
#         dict[str, Any]: A dictionary containing the status and data of the deletion process.
#     """
#     data = await location.delete_country(country_id)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/state', summary='Creates a new state', deprecated=True)
# async def create_state(params: StateCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new state.

#     Args:
#         params (StateCreateRequest): The parameters for creating a state.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The token for authentication.

#     Returns:
#         dict[str, Any]: The response containing the status and data.
#     """
#     data = await location.create_state(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/batch-state', summary='Creates a new batch of states', deprecated=True)
# async def create_state_batch(params: StateBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new batch of states.

#     Args:
#         params (StateBatchCreateRequest): The parameters for creating the state batch.
#         _token (Any): The authentication token. Defaults to Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN])).

#     Returns:
#         dict[str, Any]: A dictionary containing the status and data of the created state batch.
#     """
#     data = await location.create_state_batch(params.states)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/state-by-id/{country_id}', summary='Gets all states in a country', deprecated=True)
# async def get_all_states(country_id: str) -> dict[str, Any]:
#     """
#     Gets all states in a country.

#     Parameters:
#         country_id (str): The ID of the country.

#     Returns:
#         dict[str, Any]: A dictionary containing the data and the status of the operation.
#     """
#     data = await location.get_all_states_of_a_country(country_id)
#     return {'data': data, 'status': 'SUCCESS'}


@router.get(
    '/state-by-id/paginated/{country_id}', summary='Gets all states in a country in paginated form', responses=location_data.json_response_schemas['state-by-id_paginated_response_schema.json']
)
async def get_all_states_of_a_country_paginated(country_id: str, page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Gets all states in a country in paginated form.

    Parameters:
        country_id (str): The ID of the country.
        page (int): The page number of the results (default is 1).
        page_size (int): The number of results per page (default is 10).
        search_query (Optional[str]): An optional search query to filter the results.

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the request.
    """
    data = await location.get_all_states_of_a_country_paginated(country_id=country_id, page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.get('/state-by-name/{country_name}/{state_name}', summary='Gets a state by its name', deprecated=True)
# async def get_state_by_name(country_name: str, state_name: str) -> dict[str, Any]:
#     """
#     Gets a state by its name.

#     Args:
#         country_name (str): The name of the country.
#         state_name (str): The name of the state.

#     Returns:
#         dict[str, Any]: A dictionary containing the state data and status.

#     """
#     data = await location.get_state_by_name(country_name, state_name)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.put('/state/{state_id}', summary='Updates a state', deprecated=True)
# async def update_state(state_id: str, params: StateUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Updates a state.

#     Args:
#         state_id (str): The ID of the state to be updated.
#         params (StateUpdateRequest): The updated state parameters.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token.

#     Returns:
#         dict[str, Any]: A dictionary containing the updated state data and the status of the update.
#     """
#     data = await location.update_state(state_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/state/{state_id}', summary='Deletes a state', deprecated=True)
# async def delete_state(state_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Deletes a state.

#     Args:
#         state_id (str): The ID of the state to delete.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token.

#     Returns:
#         dict[str, Any]: A dictionary containing the status and data of the deletion.
#     """
#     data = await location.delete_state(state_id)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/city', summary='Creates a new city', deprecated=True)
# async def create_city(params: CityCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new city.

#     Args:
#         params (CityCreateRequest): The parameters for creating a new city.
#         _token (Any, optional): The token for authentication. Defaults to Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN])).

#     Returns:
#         dict[str, Any]: A dictionary containing the status and data of the created city.
#     """
#     data = data = await location.create_city(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/batch-city', summary='Creates a new batch of cities', deprecated=True)
# async def create_city_batch(params: CityBatchCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new batch of cities.

#     Parameters:
#         - params: An instance of the CityBatchCreateRequest class representing the parameters for creating the city batch.
#         - _token: An instance of the JWTAuthUser class representing the authentication token. Defaults to Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN])).

#     Returns:
#         - A dictionary with the keys 'status' and 'data'. The value of 'status' is set to 'SUCCESS' and the value of 'data' is the result of creating the city batch.
#     """
#     data = await location.create_city_batch(params.cities)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/city/{state_id}', summary='Gets all cities in a state', deprecated=True)
# async def get_all_cities(state_id: str) -> dict[str, Any]:
#     """
#     Gets all cities in a state.

#     Args:
#         state_id (str): The ID of the state.

#     Returns:
#         dict[str, Any]: A dictionary containing the data and the status of the operation.
#     """
#     data = await location.get_all_cities_of_a_state(state_id)
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/city/paginated/{state_id}', summary='Gets all cities in a state in paginated form', responses=location_data.json_response_schemas['city_paginated_response_schema.json'])
async def get_all_cities_of_a_state_paginated(state_id: str, page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Gets all cities in a state in paginated form.

    Args:
        state_id (str): The ID of the state.
        page (int, optional): The page number of the paginated results. Defaults to 1.
        page_size (int, optional): The number of results per page. Defaults to 10.
        search_query (str, optional): A search query to filter the results. Defaults to None.

    Returns:
        dict[str, Any]: A dictionary containing the paginated cities data and the status.
    """
    data = await location.get_all_cities_of_a_state_paginated(state_id=state_id, page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.get('/city/{country_name}/{state_name}/{city_name}', summary='Gets a city by its country and state', deprecated=True)
# async def get_city_by_name(country_name: str, state_name: str, city_name: str) -> dict[str, Any]:
#     """
#     Gets a city by its country and state.

#     Args:
#         country_name (str): The name of the country.
#         state_name (str): The name of the state.
#         city_name (str): The name of the city.

#     Returns:
#         dict[str, Any]: A dictionary containing the data of the city and the status of the operation.
#     """
#     data = await location.get_city_by_name(country_name, state_name, city_name)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.put('/city/{city_id}', summary='Updates a city', deprecated=True)
# async def update_city(city_id: str, params: CityUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Updates a city.

#     Args:
#         city_id (str): The ID of the city to be updated.
#         params (CityUpdateRequest): The updated city parameters.
#         _token: The token used for authentication. Defaults to JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]).

#     Returns:
#         dict[str, Any]: A dictionary containing the updated city data and the status of the update.
#     """
#     data = await location.update_city(city_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/city-by-id/{city_id}', summary='Deletes a city', deprecated=True)
# async def delete_city(city_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Deletes a city.

#     Parameters:
#     - `city_id` (str): The ID of the city to be deleted.
#     - `_token` (Depends): The JWT authentication token. Defaults to `JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN])`.

#     Returns:
#     - `dict[str, Any]`: A dictionary containing the status and data of the deletion.
#     """
#     data = await location.delete_city(city_id)
#     return {'status': 'SUCCESS', 'data': data}
