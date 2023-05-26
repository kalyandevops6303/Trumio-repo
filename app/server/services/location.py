from typing import Any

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
from app.server.static import localization
from app.server.static.collections import Collections


async def create_country(params: CountryCreateRequest) -> dict[str, Any]:
    """
    Creates a new country in the database.

    Args:
        params: A `CountryCreateRequest` object containing the country's information.

    Returns:
        A dictionary containing the newly created country's information.

    Raises:
        HTTPException: If a country with the same name already exists.
    """

    country = params.dict(exclude_none=True)

    country_exists = await core_service.read_one(Collections.COUNTRIES, data_filter={'name': params.name})

    if country_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_EXISTS)

    country = CountryCreateDB(**country)

    return await core_service.create_one(Collections.COUNTRIES, country)


async def get_all_countries() -> list[dict[str, Any]]:
    """
    Retrieves all countries from the database asynchronously.

    Returns:
        A list of dictionaries, where each dictionary represents a country.
    """
    return await core_service.read_many(Collections.COUNTRIES, data_filter={})


async def update_country(params: CountryUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing country document in the database with the provided `params`.

    Args:
        params (CountryUpdateRequest): An instance of `CountryUpdateRequest` containing the parameters to be updated.

    Returns:
        dict[str, Any]: A dictionary representing the updated country document.

    Raises:
        HTTPException: If the country document with the given ID cannot be found in the database.
    """
    country = await core_service.read_one(Collections.COUNTRIES, {'_id': params.id})

    if not country:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    country = CountryUpdateDB(**params.dict(exclude_none=True))

    return await core_service.update_one(Collections.COUNTRIES, data_filter={'_id': params.id}, update=country)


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

    await core_service.delete_one(Collections.COUNTRIES, data_filter={'_id': country_id})


async def create_state(params: StateCreateRequest) -> dict[str, Any]:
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

    country_for_state = await core_service.read_one(Collections.COUNTRIES, {'name': params.country_id})

    if not country_for_state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)

    state = StateCreateDB(**params.dict(exclude_none=True))

    return await core_service.create_one(Collections.STATES, state)


async def get_all_states_of_a_country(country_id: str) -> list[dict[str, Any]]:
    """
    Asynchronously queries the database to retrieve all states of a given country.

    Args:
        country_id (str): The ID of the country.

    Returns:
        list[dict[str, Any]]: A list of dictionaries containing information
            about each state, including the state ID, name, and any other relevant details.
    """
    return await core_service.read_many(Collections.STATES, data_filter={'country_id': country_id})


async def update_state(params: StateUpdateRequest) -> dict[str, Any]:
    """
    Asynchronously updates a state in the database.

    Args:
        params: The request parameters for updating the state.

    Returns:
        A dictionary containing the updated state.
    """
    state = await core_service.read_one(Collections.STATES, {'_id': params.id})

    if not state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    state = StateUpdateDB(**params.dict(exclude_none=True))

    return await core_service.update_one(Collections.STATES, data_filter={'_id': params.id}, update=state)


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

    await core_service.delete_one(Collections.STATES, data_filter={'_id': state_id})


async def create_city(params: CityCreateRequest) -> dict[str, Any]:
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

    state_for_city = await core_service.read_one(Collections.STATES, {'name': params.state_id})

    if not state_for_city:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    city = CityCreateDB(**params.dict(exclude_none=True))

    return await core_service.create_one(Collections.CITIES, city)


async def get_all_cities_of_a_state(state_id: str) -> list[dict[str, Any]]:
    """
    Asynchronously returns a list of dictionaries containing all the cities that belong to the given state ID.

    Args:
        state_id (str): A string representing the ID of the state whose cities are to be retrieved.

    Returns:
        list[dict[str, Any]]: A list of dictionaries containing all the cities that belong to the given state ID.
    """
    return await core_service.read_many(Collections.CITIES, data_filter={'state_id': state_id})


async def update_city(params: CityUpdateRequest) -> dict[str, Any]:
    """
    Asynchronously updates a city in the database.

    Args:
        params (CityUpdateRequest): An instance of CityUpdateRequest model representing the city to be updated.

    Returns:
        dict[str: Any]: A dictionary representing the updated city.

    Raises:
        HTTPException: If the city to be updated is not found.
    """
    city = await core_service.read_one(Collections.CITIES, {'_id': params.id})

    if not city:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_CITY_NOT_FOUND)

    city = CityUpdateDB(**params.dict(exclude_none=True))

    return await core_service.update_one(Collections.CITIES, data_filter={'_id': params.id}, update=city)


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

    await core_service.delete_one(Collections.CITIES, data_filter={'_id': city_id})
