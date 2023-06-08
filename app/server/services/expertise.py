from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.expertise import SkillsCreateDB, SkillsCreateRequest, SkillsUpdateDB, SkillsUpdateRequest, ToolsCreateDB, ToolsCreateRequest, ToolsUpdateDB, ToolsUpdateRequest
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_skill(params: SkillsCreateRequest):
    """
    Creates a new skill in the database.

    Args:
        params: A `SkillsCreateRequest` object containing the skill's information.

    Returns:
        A dictionary containing the newly created skill's information.

    Raises:
        HTTPException: If a skill with the same name already exists.
    """

    skill = params.dict(exclude_none=True)

    skill_exists = await core_service.read_one(Collections.SKILLS, data_filter={'name': params.name}, options={'_id': 1})

    if skill_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_SKILL_EXISTS)

    skill_to_create = SkillsCreateDB(**skill)

    await core_service.create_one(Collections.SKILLS, skill_to_create)

    return {'message': 'Skill created successfully!'}


async def create_skill_batch(params: list[SkillsCreateRequest]):
    """
    Creates a batch of skills objects in the database.

    Args:
        params: A list of SkillsCreateRequest objects representing the skills to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_skills = [skill.dict() for skill in params]
    skills = json_utils.filter_duplicates(total_skills)
    create_skills = [SkillsCreateDB(**skill).dict() for skill in skills]

    update_queries = [core_service.update_query(data_filter=skill, update={'$set': skill}, upsert=True) for skill in create_skills]

    await core_service.bulk_write(Collections.SKILLS, update_queries)

    return {'message': 'Skill batch created successfully!'}


async def get_all_skills() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all skills from the database.

    Returns:
        A dictionary containing skill documents.
    """
    return await core_service.read_many(Collections.SKILLS, data_filter={}, options={'_id': 1, 'name': 1})


async def update_skill(params: SkillsUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing skill in the database.

    Args:
        params: A `SkillsUpdateRequest` object containing the skill's information.

    Returns:
        A dictionary containing the updated skill's information.

    Raises:
        HTTPException: If the skill does not exist.
    """

    skills_exists = await core_service.read_one(Collections.SKILLS, data_filter={'_id': params.id}, options={'_id': 1})

    if not skills_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SKILL_NOT_FOUND)

    updated_skill = SkillsUpdateDB(name=params.name).dict(exclude_none=True)

    return await core_service.update_one(Collections.SKILLS, data_filter={'_id': params.id}, update={'$set': updated_skill})


async def delete_skill(skill_id: str):
    """
    Deletes an existing skill from the database.

    Args:
        skill_id: The id of the  skill to be deleted.
    """
    skills_exists = await core_service.read_one(Collections.SKILLS, data_filter={'_id': skill_id}, options={'_id': 1})

    if not skills_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SKILL_NOT_FOUND)

    await core_service.delete_one(Collections.SKILLS, data_filter={'_id': skill_id})

    return {'message': 'Skill deleted successfully!'}


async def create_tool(params: ToolsCreateRequest) -> dict[str, Any]:
    """
    Creates a new tool  in the database.

    Args:
        params: A `ToolsCreateRequest` object containing the tool's information.

    Returns:
        A dictionary containing the newly created tool's information.

    Raises:
        HTTPException: If a tool with the same name already exists.
    """

    tool = params.dict(exclude_none=True)

    tool_exists = await core_service.read_one(Collections.TOOLS, data_filter={'name': params.name}, options={'_id': 1})

    if tool_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_TOOL_EXISTS)

    tool_to_create = ToolsCreateDB(**tool)
    await core_service.create_one(Collections.TOOLS, tool_to_create)

    return {'message': 'Tool created successfully!'}


async def create_tool_batch(params: list[ToolsCreateRequest]):
    """
    Creates a batch of tool objects in the database.

    Args:
        params: A list of ToolsCreateRequest objects representing the tools to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_tools = [tool.dict() for tool in params]
    tools = json_utils.filter_duplicates(total_tools)
    create_talent_roles = [ToolsCreateDB(**tool).dict() for tool in tools]

    update_queries = [core_service.update_query(data_filter=tool, update={'$set': tool}, upsert=True) for tool in create_talent_roles]

    await core_service.bulk_write(Collections.TOOLS, update_queries)

    return {'message': 'Tool batch created successfully!'}


async def get_all_tools() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all tool from the database.

    Returns:
        A dictionary containing tool documents.
    """
    return await core_service.read_many(Collections.TOOLS, data_filter={}, options={'_id': 1, 'name': 1})


async def update_tool(params: ToolsUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing tool  in the database.

    Args:
        params: A `ToolsUpdateRequest` object containing the tool's information.

    Returns:
        A dictionary containing the updated tool's information.

    Raises:
        HTTPException: If the tool  does not exist.
    """

    tool_exists = await core_service.read_one(Collections.TOOLS, data_filter={'_id': params.id}, options={'_id': 1})

    if not tool_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TOOL_NOT_FOUND)

    updated_tool = ToolsUpdateDB(name=params.name).dict(exclude_none=True)

    return await core_service.update_one(Collections.TOOLS, data_filter={'_id': params.id}, update={'$set': updated_tool})


async def delete_tool(tool_id: str):
    """
    Deletes an existing tool from the database.

    Args:
        tool_id: The id of the tool to be deleted.
    """
    tool_exists = await core_service.read_one(Collections.TOOLS, data_filter={'_id': tool_id}, options={'_id': 1})

    if not tool_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TOOL_NOT_FOUND)

    await core_service.delete_one(Collections.TOOLS, data_filter={'_id': tool_id})

    return {'message': 'Tool deleted successfully!'}
