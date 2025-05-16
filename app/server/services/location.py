from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.location import (
    CityCreateDB,
    CityCreateRequest,
    CityUpdateDB,
    CityUpdateRequest,
    CountryCreateDB,
    CountryCreateRequest,
    CountryUpdateDB,
    CountryUpdateRequest,
    StateCreateDB,
    StateCreateRequest,
    StateUpdateDB,
    StateUpdateRequest,
)
from app.server.static import constants, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_country(params: CountryCreateRequest):
    """
    Creates a new country in the database.

    Args:
        params: A `CountryCreateRequest` object containing the country's information.

    Returns:
        A dictionary containing the newly created country's information.

    Raises:
        HTTPException: If a country with the same name already exists.
    """

    country = params.model_dump(exclude_none=True)

    country_exists = await core_service.read_one(Collections.COUNTRIES, data_filter={'name': params.name})

    if country_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_EXISTS)

    country = CountryCreateDB(**country)

    await core_service.create_one(Collections.COUNTRIES, country.model_dump())

    return {'message': 'Country created successfully!'}


async def create_country_batch(params: list[CountryCreateRequest]):
    """
    Asynchronously creates multiple countries in the database.

    Args:
        params: A list of CountryCreateRequest objects representing the countries to be created.

    Returns:
        A list of dictionaries representing the created countries.
    """
    total_countries = [country.model_dump() for country in params]
    countries = json_utils.filter_duplicates(total_countries)
    # remove duplicate entries present in the request

    create_countries = [CountryCreateDB(**country).model_dump() for country in countries]

    update_queries = [core_service.update_query(data_filter=country, update={'$set': country}, upsert=True) for country in create_countries]

    await core_service.bulk_write(Collections.COUNTRIES, update_queries)

    return {'message': 'Countries created successfully!'}


async def get_all_countries() -> list[dict[str, Any]]:
    """
    Retrieves all countries from the database asynchronously.

    Returns:
        A list of dictionaries, where each dictionary represents a country.
    """
    return await core_service.read_many(Collections.COUNTRIES, data_filter={'is_deleted': False}, options=constants.COUNTRIES_DATA_FIELDS, sort={'name': 1})


async def get_all_countries_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of countries data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by countries name.

    Returns:
        list[dict[str, Any]]: A list of countries data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}, 'is_deleted': False}}, {'$project': constants.COUNTRIES_DATA_FIELDS}, {'$sort': {'name': 1}}]
        if search_query
        else [{'$match': {'is_deleted': False}}, {'$project': constants.COUNTRIES_DATA_FIELDS}, {'$sort': {'name': 1}}]
    )
    return await core_service.query_read(collection_name=Collections.COUNTRIES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def get_country_by_id(country_id: str) -> dict[str, Any]:
    """
    Retrieves a country from the database asynchronously.

    Args:
        country_id (str): The unique identifier of the country to be retrieved.

    Returns:
        A dictionary representing the country.
    """
    return await core_service.read_one(Collections.COUNTRIES, data_filter={'_id': country_id}, options=constants.COUNTRIES_DATA_FIELDS)


async def get_country_by_name(country_name: str) -> dict[str, Any]:
    """
    Retrieves a country from the database asynchronously.

    Args:
        country_name (str): The name of the country to be retrieved.

    Returns:
        A dictionary representing the country.
    """
    return await core_service.read_one(Collections.COUNTRIES, data_filter={'name': country_name}, options=constants.COUNTRIES_DATA_FIELDS)


async def update_country(country_id: str, params: CountryUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing country document in the database with the provided `params`.

    Args:
        country_id (str): The unique identifier of the country to be updated.
        params (CountryUpdateRequest): An instance of `CountryUpdateRequest` containing the parameters to be updated.

    Returns:
        dict[str, Any]: A dictionary representing the updated country document.

    Raises:
        HTTPException: If the country document with the given ID cannot be found in the database.
    """
    country = await core_service.read_one(Collections.COUNTRIES, {'_id': country_id})

    if not country:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    to_update = params.model_dump(exclude_none=True)
    del to_update['id']
    country = CountryUpdateDB(**to_update).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.COUNTRIES, data_filter={'_id': country_id}, update={'$set': country})


async def delete_country(country_id: str):
    """
    Deletes a country from the database by its unique identifier.

    Args:
        country_id (str): The unique identifier of the country to be deleted.

    Raises:
        HTTPException: If the given country ID is not found in the database or if the country has already been deleted.

    Returns:
        None
    """
    country = await core_service.read_one(Collections.COUNTRIES, data_filter={'_id': country_id})
    if not country or country['is_deleted']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    country_update = {'is_deleted': True}
    await core_service.update_one(Collections.COUNTRIES, data_filter={'_id': country_id}, update={'$set': country_update})

    return {'message': 'Country deleted successfully!'}


async def create_state(params: StateCreateRequest):
    """
    Asynchronously creates a new state in the database.

    Args:
        params: A StateCreateRequest object containing the parameters for the new state.

    Returns:
        A dictionary containing the newly created state.

    Raises:
        HTTPException: If the state already exists or the country associated with the state is not found.
    """
    state_exists = await core_service.read_one(Collections.STATES, {'name': params.name})

    if state_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='State exists')

    country_for_state = await core_service.read_one(Collections.COUNTRIES, {'_id': params.country_id})

    if not country_for_state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    state = StateCreateDB(**params.model_dump(exclude_none=True))

    await core_service.create_one(Collections.STATES, state.model_dump())

    return {'message': 'State created successfully!'}


async def create_state_batch(params: list[StateCreateRequest]):
    """
    Create multiple state documents in the database.

    Args:
        states: A list of StateCreateRequest objects representing the states to be created.

    Returns:
        A dictionary containing the result of the create operation.
        The keys of the dictionary are the IDs of the created states.
    """
    total_sates = [state.model_dump() for state in params]
    states = json_utils.filter_duplicates(total_sates)

    states_create = [StateCreateDB(**state).model_dump() for state in states]
    update_queries = [core_service.update_query(data_filter=state_to_create, update={'$set': state_to_create}, upsert=True) for state_to_create in states_create]
    await core_service.bulk_write(Collections.STATES, update_queries)
    return {'message': 'States created successfully!'}


async def get_all_states_of_a_country(country_id: str) -> list[dict[str, Any]]:
    """
    Asynchronously queries the database to retrieve all states of a given country.

    Args:
        country_id (str): The ID of the country.

    Returns:
        list[dict[str, Any]]: A list of dictionaries containing information
            about each state, including the state ID, name, and any other relevant details.
    """
    return await core_service.read_many(Collections.STATES, data_filter={'country_id': country_id, 'is_deleted': False}, options=constants.STATE_DATA_FIELDS, sort={'name': 1})


async def get_all_states_of_a_country_paginated(country_id: str, page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:

    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'country_id': country_id}}, {'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.STATE_DATA_FIELDS}]
        if search_query
        else [{'$match': {'country_id': country_id}}, {'$sort': {'name': 1}}, {'$project': constants.STATE_DATA_FIELDS}]
    )

    return await core_service.query_read(collection_name=Collections.STATES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def get_state_by_id(state_id: str) -> dict[str, Any]:
    """
    Retrieves a state from the database asynchronously.

    Args:
        state_id (str): The unique identifier of the state to be retrieved.

    Returns:
        A dictionary representing the state.
    """
    return await core_service.read_one(Collections.STATES, data_filter={'_id': state_id}, options=constants.STATE_DATA_FIELDS)


async def get_state_by_name(country_name: str, state_name: str) -> dict[str, Any]:
    """
    Retrieves a state from the database asynchronously.

    Args:
        country_name (str): The name of the country.
        state_name (str): The name of the country to be retrieved.

    Returns:
        A dictionary representing the state.
    """
    aggregate_query: list[dict[str, Any]] = [
        {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_id', 'foreignField': '_id', 'as': 'country'}},
        {'$unwind': {'path': '$country', 'preserveNullAndEmptyArrays': True}},
        {'$match': {'$and': [{'country.name': country_name}, {'name': state_name}]}},
        {'$project': constants.STATE_DATA_FIELDS},
    ]

    result = await core_service.query_read(collection_name=Collections.STATES, aggregate=aggregate_query)
    return result[0] if result else {}


async def update_state(state_id: str, params: StateUpdateRequest) -> dict[str, Any]:
    """
    Asynchronously updates a state in the database.

    Args:
        state_id (str): The unique identifier of the state to be updated.
        params: The request parameters for updating the state.

    Returns:
        A dictionary containing the updated state.
    """
    state = await core_service.read_one(Collections.STATES, {'_id': state_id})

    if not state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    to_update = params.model_dump(exclude_none=True)
    del to_update['id']
    state = StateUpdateDB(**to_update).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.STATES, data_filter={'_id': state_id}, update={'$set': state})


async def delete_state(state_id: str):
    """
    Asynchronously deletes a state from the database based on the given state_id.

    Args:
        state_id (str): A string representing the ID of the state to be deleted.

    Raises:
        HTTPException: If the state is not found or is already deleted.

    Returns:
        None
    """
    state = await core_service.read_one(Collections.STATES, data_filter={'_id': state_id})
    if not state or state['is_deleted']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    state_update = {'is_deleted': True}
    await core_service.update_one(Collections.STATES, data_filter={'_id': state_id}, update={'$set': state_update})

    return {'message': 'State deleted successfully!'}


async def create_city(params: CityCreateRequest):
    """
    Create a new city in the database.

    Args:
        params: The request payload containing the city's information.
            `CityCreateRequest` object containing the following attributes:
                - name (str): The name of the city.
                - state_id (str): The id of the state in which the city is located. Must exist in the database.

    Returns:
        A dictionary containing the newly created city's information, including the following keys:
            - id (str): The unique identifier of the city.
            - name (str): The name of the city.
            - state_id (str): The id of the state in which the city is located.

    Raises:
        HTTPException: If a city with the same name already exists or if the state_id provided does not exist.
    """
    city_exists = await core_service.read_one(Collections.CITIES, {'name': params.name})

    if city_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_EXISTS)

    state_for_city = await core_service.read_one(Collections.STATES, {'_id': params.state_id, 'is_deleted': False})

    if not state_for_city:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    if state_for_city['country_id'] != params.country_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    city = CityCreateDB(**params.model_dump(exclude_none=True))

    await core_service.create_one(Collections.CITIES, city.model_dump())

    return {'message': 'City created successfully!'}


async def create_city_batch(params: list[CityCreateRequest]):
    """
    Create multiple city documents in the database.

    Args:
        cities: A list of CityCreateRequest objects representing the cities to be created.

    Returns:
        A dictionary containing the result of the create operation.
        The keys of the dictionary are the IDs of the created cities.
    """
    total_cities = [city.model_dump() for city in params]
    cities = json_utils.filter_duplicates(total_cities)

    cities_create = [CityCreateDB(**city).model_dump() for city in cities]

    update_queries = [core_service.update_query(data_filter=city_to_create, update={'$set': city_to_create}, upsert=True) for city_to_create in cities_create]
    await core_service.bulk_write(Collections.CITIES, update_queries)

    return {'message': 'Cities created successfully!'}


async def get_all_cities_of_a_state(state_id: str) -> list[dict[str, Any]]:
    """
    Asynchronously returns a list of dictionaries containing all the cities that belong to the given state ID.

    Args:
        state_id (str): A string representing the ID of the state whose cities are to be retrieved.

    Returns:
        list[dict[str, Any]]: A list of dictionaries containing all the cities that belong to the given state ID.
    """
    return await core_service.read_many(Collections.CITIES, data_filter={'state_id': state_id, 'is_deleted': False}, options=constants.CITIES_DATA_FIELDS, sort={'name': 1})


async def get_all_cities_of_a_state_paginated(state_id: str, page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:

    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'state_id': state_id}}, {'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.CITIES_DATA_FIELDS}]
        if search_query
        else [{'$match': {'state_id': state_id}}, {'$sort': {'name': 1}}, {'$project': constants.CITIES_DATA_FIELDS}]
    )
    return await core_service.query_read(collection_name=Collections.CITIES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def get_city_by_id(city_id: str) -> dict[str, Any]:
    """
    Retrieves a city from the database asynchronously.

    Args:
        city_id (str): The unique identifier of the city to be retrieved.

    Returns:
        A dictionary representing the city.
    """
    return await core_service.read_one(Collections.CITIES, data_filter={'_id': city_id, 'is_deleted': False}, options=constants.CITIES_DATA_FIELDS)


async def get_city_by_name(country_name: str, state_name: str, city_name: str) -> dict[str, Any]:
    """
    Retrieves a city from the database asynchronously.

    Args:
        country_name (str): The name of the country.
        city_name (str): The name of the city to be retrieved.
        state_name (str): The name of the state of the city to be retrieved.

    Returns:
        A dictionary representing the city.
    """
    aggregate_query: list[dict[str, Any]] = [
        {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_id', 'foreignField': '_id', 'as': 'country'}},
        {'$unwind': {'path': '$country', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.STATES, 'localField': 'state_id', 'foreignField': '_id', 'as': 'state'}},
        {'$unwind': {'path': '$state', 'preserveNullAndEmptyArrays': True}},
        {'$match': {'$and': [{'country.name': country_name}, {'state.name': state_name}, {'name': city_name}]}},
        {'$project': constants.CITIES_DATA_FIELDS},
    ]

    result = await core_service.query_read(collection_name=Collections.CITIES, aggregate=aggregate_query)
    return result[0] if result else {}


async def update_city(city_id: str, params: CityUpdateRequest) -> dict[str, Any]:
    """
    Asynchronously updates a city in the database.

    Args:
        city_id (str): The unique identifier of the city to be updated.
        params (CityUpdateRequest): An instance of CityUpdateRequest model representing the city to be updated.

    Returns:
        dict[str: Any]: A dictionary representing the updated city.

    Raises:
        HTTPException: If the city to be updated is not found.
    """
    city = await core_service.read_one(Collections.CITIES, {'_id': city_id})

    if not city:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_CITY_NOT_FOUND)

    to_update = params.model_dump(exclude_none=True)
    city = CityUpdateDB(**to_update).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.CITIES, data_filter={'_id': city_id}, update={'$set': city})


async def delete_city(city_id: str):
    """
    Asynchronously deletes a city with the given city ID.

    Args:
        city_id: The ID of the city to delete.

    Raises:
        HTTPException: If the city cannot be found or has already been deleted.

    Returns:
        None
    """
    city = await core_service.read_one(Collections.CITIES, data_filter={'_id': city_id})
    if not city or city['is_deleted']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_CITY_NOT_FOUND)

    update = {'is_deleted': True}
    await core_service.update_one(Collections.CITIES, data_filter={'_id': city_id}, update={'$set': update})

    return {'message': 'City deleted successfully!'}
