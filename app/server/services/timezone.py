from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.timezone import TimezoneCreateDB, TimezoneCreateRequest, TimezoneUpdateDB, TimezoneUpdateRequest
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_timezone(params: TimezoneCreateRequest):
    """
    Creates a new timezone in the database.

    Args:
        params: A `TimezoneCreateRequest` object containing the timezone's information.

    Returns:
        A dictionary containing the newly created timezone's information.

    Raises:
        HTTPException: If a timezone with the same name already exists.
    """

    timezone = params.dict(exclude_none=True)

    timezone_exists = await core_service.read_one(Collections.TIMEZONES, data_filter={'name': params.name})

    if timezone_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_TIMEZONE_EXISTS)

    timezone = TimezoneCreateDB(**timezone)

    await core_service.create_one(Collections.TIMEZONES, timezone)

    return {'message': 'Timezone created successfully!'}


async def create_timezone_batch(params: list[TimezoneCreateRequest]):
    """
    Creates a batch of timezone objects in the database.

    Args:
        params: A list of TimezoneCreateRequest objects representing the timezones to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_timezones = [time.dict() for time in params]
    timezones = json_utils.filter_duplicates(total_timezones)
    create_timezones = [TimezoneCreateDB(**timezone).dict() for timezone in timezones]

    update_queries = [core_service.update_query(data_filter=timezone_to_create, update={'$set': timezone_to_create}, upsert=True) for timezone_to_create in create_timezones]
    await core_service.bulk_write(Collections.TIMEZONES, update_queries)

    return {'message': 'Timezone batch created successfully!'}


async def get_all_timezone() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.TIMEZONES, data_filter={}, options={'_id': 1, 'name': 1, 'abbreviation': 1})


async def update_timezone(params: TimezoneUpdateRequest) -> dict[str, Any]:
    """
    Updates a timezone in the database.

    Args:
        params: A `TimezoneUpdateRequest` object containing the timezone's information.

    Returns:
        A dictionary containing the updated timezone's information.

    Raises:
        HTTPException: If a timezone with the same name does not exist.
    """

    timezone = params.dict(exclude_none=True)

    timezone_exists = await core_service.read_one(Collections.TIMEZONES, data_filter={'_id': params.id})

    if not timezone_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TIMEZONE_NOT_FOUND)

    del timezone['id']
    timezone = TimezoneUpdateDB(**timezone).dict(exclude_none=True)

    return await core_service.update_one(Collections.TIMEZONES, data_filter={'_id': params.id}, update={'$set': timezone})


async def delete_timezone(timezone_id: str):
    """
    Asynchronously deletes a timezone from the database.

    Args:
        timezone_id (str): A string representing the id of the timezone to delete.

    Returns:
        Awaitable: An awaitable that resolves when the operation is complete.
    """
    await core_service.delete_one(Collections.TIMEZONES, data_filter={'_id': timezone_id})

    return {'message': 'Timezone deleted successfully!'}
