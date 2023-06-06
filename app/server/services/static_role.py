from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.static_role import CreateRoleDB, CreateRoleRequest, UpdateRoleDB, UpdateRoleRequest
from app.server.static import localization
from app.server.static.collections import Collections


async def create_talent_role(params: CreateRoleRequest):
    """
    Creates a new talent role in the database.

    Args:
        params: A `CreateRoleRequest` object containing the talent role's information.

    Returns:
        A dictionary containing the newly created talent role's information.

    Raises:
        HTTPException: If a talent role with the same name already exists.
    """

    talent_role = params.dict(exclude_none=True)

    talent_role_exists = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'name': params.name}, options={'_id': 1})

    if talent_role_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_TALENT_ROLE_EXISTS)

    talent_role = CreateRoleDB(**talent_role)

    await core_service.create_one(Collections.TALENT_ROLES, talent_role)

    return {'message': 'Talent role created successfully!'}


async def create_talent_role_batch(params: list[CreateRoleRequest]):
    """
    Creates a new batch of talent roles in the database.

    Args:
        params: A list of `CreateRoleRequest` objects containing the talent role's information.

    Returns:
        A dictionary containing the newly created talent role's information.
    """

    talent_role_name_params = list({talent_role.name for talent_role in params})

    talent_role_exists = await core_service.read_many(Collections.TALENT_ROLES, data_filter={'name': {'$in': talent_role_name_params}}, options={'name': 1})
    talent_role_exits_name = [talent['name'] for talent in talent_role_exists]
    filterd_talent_role = [talent for talent in params if talent.name not in talent_role_exits_name]

    talent_role_to_crate = []
    if len(talent_role_name_params) < len(params):
        talent_role_names = []
        for talent in filterd_talent_role:
            talent = talent.dict()
            if talent['name'] not in talent_role_names:
                talent_role_to_crate.append(talent)
                talent_role_names.append(talent['name'])
    else:
        talent_role_to_crate = [talent.dict() for talent in filterd_talent_role]

    create_talent_roles = [CreateRoleDB(**talent_role).dict() for talent_role in talent_role_to_crate]

    await core_service.create_many(Collections.TALENT_ROLES, create_talent_roles)

    return {'message': 'Talent roles created successfully!'}


async def get_all_talent_roles() -> list[dict[str, Any]]:
    return await core_service.read_many(Collections.TALENT_ROLES, data_filter={})


async def update_talent_role(params: UpdateRoleRequest) -> dict[str, Any]:
    """
    Updates a talent role in the database.

    Args:
        params: A `UpdateRoleRequest` object containing the talent role's information.

    Returns:
        A dictionary containing the updated talent role's information.

    Raises:
        HTTPException: If a talent role with the same name does not exist.
    """
    talent_role_exists = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'name': params.name}, options={'_id': 1})

    if not talent_role_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_TALENT_ROLE_NOT_FOUND)

    talent_role = UpdateRoleDB(name=params.name).dict(exclude_none=True)

    return await core_service.update_one(Collections.TALENT_ROLES, data_filter={'_id': params.id}, update={'$set': talent_role})


async def delete_talent_role(talent_role_id: str) -> dict[str, Any]:
    """
    Deletes a talent role in the database.

    Args:
        params: A `UpdateRoleRequest` object containing the talent role's information.

    Returns:
        A dictionary containing the deleted talent role's information.

    Raises:
        HTTPException: If a talent role with the same name does not exist.
    """
    talent_role_exists = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': talent_role_id}, options={'_id': 1})

    if not talent_role_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_TALENT_ROLE_NOT_FOUND)

    await core_service.delete_one(Collections.TALENT_ROLES, data_filter={'_id': talent_role_id})

    return {'message': 'Role deleted successfully'}
