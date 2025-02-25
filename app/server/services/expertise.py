from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.expertise import (
    CertificateCreateDB,
    CertificateCreateRequest,
    CertificateUpdateDB,
    CertificateUpdateRequest,
    SkillsCreateDB,
    SkillsCreateRequest,
    SkillsUpdateDB,
    SkillsUpdateRequest,
    ToolsCreateDB,
    ToolsCreateRequest,
    ToolsUpdateDB,
    ToolsUpdateRequest,
)
from app.server.static import constants, localization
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

    skill = params.model_dump(exclude_none=True)

    skill_exists = await core_service.read_one(Collections.SKILLS, data_filter={'name': params.name}, options={'_id': 1})

    if skill_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_SKILL_EXISTS)

    skill_to_create = SkillsCreateDB(**skill)

    await core_service.create_one(Collections.SKILLS, skill_to_create.model_dump())

    return {'message': 'Skill created successfully!'}


async def create_skill_batch(params: list[SkillsCreateRequest]):
    """
    Creates a batch of skills objects in the database.

    Args:
        params: A list of SkillsCreateRequest objects representing the skills to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_skills = [skill.model_dump() for skill in params]
    skills = json_utils.filter_duplicates(total_skills)
    create_skills = [SkillsCreateDB(**skill).model_dump() for skill in skills]

    update_queries = [core_service.update_query(data_filter=skill, update={'$set': skill}, upsert=True) for skill in create_skills]

    await core_service.bulk_write(Collections.SKILLS, update_queries)

    return {'message': 'Skill batch created successfully!'}


async def get_all_skills() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all skills from the database.

    Returns:
        A dictionary containing skill documents.
    """
    return await core_service.read_many(Collections.SKILLS, data_filter={'is_deleted': False}, options=constants.EXPERTISE_DATA_FIELDS, sort={'name': 1})


async def search_skills_by_name(skills: list[str]) -> list[dict[str, Any]]:
    skills = set(skills)
    skills = list(skills)
    return await core_service.read_many(Collections.SKILLS, data_filter={'name': {'$in': skills}}, options=constants.EXPERTISE_DATA_FIELDS)


async def get_all_skills_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of skills data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by tools name.

    Returns:
        list[dict[str, Any]]: A list of skills data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}, 'is_deleted': False}}, {'$project': constants.EXPERTISE_DATA_FIELDS}, {'$sort': {'name': 1}}]
        if search_query
        else [{'$match': {'is_deleted': False}}, {'$project': constants.EXPERTISE_DATA_FIELDS}, {'$sort': {'name': 1}}]
    )

    return await core_service.query_read(collection_name=Collections.SKILLS, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_skill(skill_id: str, params: SkillsUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing skill in the database.

    Args:
        skill_id: The id of the skill to be updated.
        params: A `SkillsUpdateRequest` object containing the skill's information.

    Returns:
        A dictionary containing the updated skill's information.

    Raises:
        HTTPException: If the skill does not exist.
    """

    skills_exists = await core_service.read_one(Collections.SKILLS, data_filter={'_id': skill_id}, options={'_id': 1})

    if not skills_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SKILL_NOT_FOUND)

    updated_skill = SkillsUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.SKILLS, data_filter={'_id': skill_id}, update={'$set': updated_skill})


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

    tool = params.model_dump(exclude_none=True)

    tool_exists = await core_service.read_one(Collections.TOOLS, data_filter={'name': params.name}, options={'_id': 1})

    if tool_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_TOOL_EXISTS)

    tool_to_create = ToolsCreateDB(**tool)
    await core_service.create_one(Collections.TOOLS, tool_to_create.model_dump())

    return {'message': 'Tool created successfully!'}


async def create_tool_batch(params: list[ToolsCreateRequest]):
    """
    Creates a batch of tool objects in the database.

    Args:
        params: A list of ToolsCreateRequest objects representing the tools to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_tools = [tool.model_dump() for tool in params]
    tools = json_utils.filter_duplicates(total_tools)
    create_talent_roles = [ToolsCreateDB(**tool).model_dump() for tool in tools]

    update_queries = [core_service.update_query(data_filter=tool, update={'$set': tool}, upsert=True) for tool in create_talent_roles]

    await core_service.bulk_write(Collections.TOOLS, update_queries)

    return {'message': 'Tool batch created successfully!'}


async def get_all_tools() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all tool from the database.

    Returns:
        A dictionary containing tool documents.
    """
    return await core_service.read_many(Collections.TOOLS, data_filter={'is_deleted': False}, options=constants.EXPERTISE_DATA_FIELDS, sort={'name': 1})


async def search_tools_by_name(tools: list[str]) -> list[dict[str, Any]]:
    tools = set(tools)
    tools = list(tools)
    return await core_service.read_many(Collections.TOOLS, data_filter={'name': {'$in': tools}}, options=constants.EXPERTISE_DATA_FIELDS)


async def get_all_tools_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of tools data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by tools name.

    Returns:
        list[dict[str, Any]]: A list of tools data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}, 'is_deleted': False}}, {'$sort': {'name': 1}}, {'$project': constants.EXPERTISE_DATA_FIELDS}]
        if search_query
        else [{'$match': {'is_deleted': False}}, {'$sort': {'name': 1}}, {'$project': constants.EXPERTISE_DATA_FIELDS}]
    )
    return await core_service.query_read(collection_name=Collections.TOOLS, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_tool(tool_id: str, params: ToolsUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing tool  in the database.

    Args:
        tool_id: The id of the tool to be updated.
        params: A `ToolsUpdateRequest` object containing the tool's information.

    Returns:
        A dictionary containing the updated tool's information.

    Raises:
        HTTPException: If the tool  does not exist.
    """

    tool_exists = await core_service.read_one(Collections.TOOLS, data_filter={'_id': tool_id}, options={'_id': 1})

    if not tool_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TOOL_NOT_FOUND)

    updated_tool = ToolsUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.TOOLS, data_filter={'_id': tool_id}, update={'$set': updated_tool})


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


async def create_certificate(params: CertificateCreateRequest) -> dict[str, Any]:
    """
    Creates a new certificate  in the database.

    Args:
        params: A `CertificateCreateRequest` object containing the certificate's information.

    Returns:
        A dictionary containing the newly created certificate's information.

    Raises:
        HTTPException: If a certificate with the same name already exists.
    """

    certificate = params.model_dump(exclude_none=True)

    certificate_exists = await core_service.read_one(Collections.CERTIFICATES, data_filter={'name': params.name}, options={'_id': 1})

    if certificate_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_CERTIFICATE_EXISTS)

    certificate_to_create = CertificateCreateDB(**certificate)
    await core_service.create_one(Collections.CERTIFICATES, certificate_to_create.model_dump())

    return {'message': 'Certificate created successfully!'}


async def create_certificate_batch(params: list[CertificateCreateRequest]):
    """
    Creates a batch of certificate objects in the database.

    Args:
        params: A list of CertificateCreateRequest objects representing the certificates to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    total_certificates = [certificate.model_dump() for certificate in params]
    certificates = json_utils.filter_duplicates(total_certificates)
    create_certificates = [CertificateCreateDB(**certificate).model_dump() for certificate in certificates]

    update_queries = [core_service.update_query(data_filter=certificate, update={'$set': certificate}, upsert=True) for certificate in create_certificates]

    await core_service.bulk_write(Collections.CERTIFICATES, update_queries)

    return {'message': 'Certificate batch created successfully!'}


async def get_all_certificates() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all certificates from the database.

    Returns:
        A dictionary containing certificate documents.
    """
    return await core_service.read_many(Collections.CERTIFICATES, data_filter={'is_deleted': False}, sort={'name': 1}, options=constants.EXPERTISE_DATA_FIELDS)


async def get_all_certificates_paginated(page: int, page_size: int, search_query: Optional[str]) -> list[dict[str, Any]]:
    """
    Asynchronously retrieves a paginated list of certificate data from the database filtered by a search query.

    Args:
        page (int): The current page number.
        page_size (int): The number of items per page.
        search_query (Optional[str]): An optional search query to filter the results by certificate name.

    Returns:
        list[dict[str, Any]]: A list of certificate data as dictionaries.
    """
    aggregate_query: list[dict[str, Any]] = (
        [{'$match': {'name': {'$regex': search_query, '$options': 'i'}}}, {'$sort': {'name': 1}}, {'$project': constants.EXPERTISE_DATA_FIELDS}]
        if search_query
        else [{'$sort': {'name': 1}}, {'$project': constants.EXPERTISE_DATA_FIELDS}]
    )
    return await core_service.query_read(collection_name=Collections.CERTIFICATES, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)


async def update_certificate(certificate_id, params: CertificateUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing certificate  in the database.

    Args:
        certificate_id: The id of the certificate to be updated.
        params: A `CertificateUpdateRequest` object containing the certificate's information.

    Returns:
        A dictionary containing the updated certificate's information.

    Raises:
        HTTPException: If the certificate  does not exist.
    """

    certificate_exists = await core_service.read_one(Collections.CERTIFICATES, data_filter={'_id': certificate_id}, options={'_id': 1})

    if not certificate_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CERTIFICATE_NOT_FOUND)

    updated_certificate = CertificateUpdateDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.CERTIFICATES, data_filter={'_id': certificate_id}, update={'$set': updated_certificate})


async def delete_certificate(certificate_id: str):
    """
    Deletes an existing certificate from the database.

    Args:
        certificate_id: The id of the certificate to be deleted.
    """
    certificate_exists = await core_service.read_one(Collections.CERTIFICATES, data_filter={'_id': certificate_id}, options={'_id': 1})

    if not certificate_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CERTIFICATE_NOT_FOUND)

    await core_service.delete_one(Collections.CERTIFICATES, data_filter={'_id': certificate_id})

    return {'message': 'Certificate deleted successfully!'}
