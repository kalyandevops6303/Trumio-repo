from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.project_area import ProjectAreaCreateDB, ProjectAreaCreateRequest, ProjectAreaUpdateDB, ProjectAreaUpdateRequest
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_area(params: ProjectAreaCreateRequest):
    """
    Creates a new area in the database.

    Args:
        params: A `ProjectAreaCreateRequest` object containing the area's information.

    Returns:
        A dictionary containing the newly created area's information.

    Raises:
        HTTPException: If a area with the same name already exists.
    """

    area = params.dict(exclude_none=True)

    area_exists = await core_service.read_one(Collections.PROJECT_AREA, data_filter={'area': params.area})

    if area_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_AREA_EXISTS)

    area = ProjectAreaCreateDB(**area)

    await core_service.create_one(Collections.PROJECT_AREA, area)

    return {'message': 'Area created successfully!'}


async def create_area_batch(params: list[ProjectAreaCreateRequest]):
    """
    Creates a batch of area objects in the database.

    Args:
        params: A list of ProjectAreaCreateRequest objects representing the areas to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_areas = [area.dict() for area in params]
    areas = json_utils.filter_duplicates(total_areas)
    create_talent_roles = [ProjectAreaCreateDB(**area).dict() for area in areas]

    update_queries = [core_service.update_query(data_filter=area, update={'$set': area}, upsert=True) for area in create_talent_roles]

    await core_service.bulk_write(Collections.PROJECT_AREA, update_queries)

    return {'message': 'Project Area batch created successfully!'}


async def get_all_area() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.PROJECT_AREA, data_filter={}, options={'_id': 1, 'area': 1})


async def update_area(params: ProjectAreaUpdateRequest) -> dict[str, Any]:
    """
    Updates an area in the database.

    Args:
        params: A `ProjectAreaUpdateRequest` object containing the area's information.

    Returns:
        A dictionary containing the updated area's information.

    Raises:
        HTTPException: If a area with the same name does not exist.
    """

    area = params.dict(exclude_none=True)

    area_exists = await core_service.read_one(Collections.PROJECT_AREA, data_filter={'_id': params.id})

    if not area_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_AREA_NOT_FOUND)

    area = ProjectAreaUpdateDB(area=params.area).dict(exclude_none=True)

    return await core_service.update_one(Collections.PROJECT_AREA, data_filter={'_id': params.id}, update={'$set': area})


async def delete_area(area_id: str):
    """
    Asynchronously deletes an area from the database.

    Args:
        area_id (str): A string representing the id of the area to delete.

    Returns:
        Awaitable: An awaitable that resolves when the operation is complete.
    """
    await core_service.delete_one(Collections.PROJECT_AREA, data_filter={'_id': area_id})

    return {'message': 'Area deleted successfully!'}
