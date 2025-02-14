from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.rating_tags import CreateTagsDB, CreateTagsRequest, UpdateTagsDB, UpdateTagsRequest
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import json_utils


async def create_rating_tag(params: CreateTagsRequest):
    """
    Creates a new rating tag in the database.

    Args:
        params: A `CreateTagsRequest` object containing the talent tag's information.

    Returns:
        A dictionary containing the newly created talent tag's information.

    Raises:
        HTTPException: If a talent tag with the same name already exists.
    """

    rating_tag = params.model_dump(exclude_none=True)

    rating_tag_exists = await core_service.read_one(Collections.RATING_TAGS, data_filter={'name': params.name}, options={'_id': 1})

    if rating_tag_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_RATING_TAG_EXISTS)

    rating_tag = CreateTagsDB(**rating_tag)

    await core_service.create_one(Collections.RATING_TAGS, rating_tag.model_dump())

    return {'message': 'rating tag created successfully!'}


async def create_rating_tag_batch(params: list[CreateTagsRequest]):
    """
    Creates a new batch of rating tags in the database.

    Args:
        params: A list of `CreateTagsRequest` objects containing the talent tag's information.

    Returns:
        A dictionary containing the newly created talent tag's information.
    """

    total_tags = [tag.model_dump() for tag in params]
    tags = json_utils.filter_duplicates(total_tags)
    create_rating_tags = [CreateTagsDB(**rating_tag).model_dump() for rating_tag in tags]

    update_queries = [core_service.update_query(data_filter=tag, update={'$set': tag}, upsert=True) for tag in create_rating_tags]

    await core_service.bulk_write(Collections.RATING_TAGS, update_queries)

    return {'message': 'rating tags created successfully!'}


async def get_all_rating_tags() -> list[dict[str, Any]]:
    aggregate_query: list[dict[str, Any]] = [{'$group': {'_id': '$star', 'tags': {'$push': {'_id': '$_id', 'name': '$name'}}}}, {'$project': {'star': '$_id', 'tags': 1}}]
    return await core_service.query_read(collection_name=Collections.RATING_TAGS, aggregate=aggregate_query)


async def get_all_rating_tags_filtered(tag_for: enums.Entity) -> list[dict[str, Any]]:
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'tag_for': tag_for.value}},
        {'$group': {'_id': '$star', 'tags': {'$push': {'_id': '$_id', 'name': '$name'}}}},
        {'$project': {'star': '$_id', 'tags': 1}},
    ]
    return await core_service.query_read(collection_name=Collections.RATING_TAGS, aggregate=aggregate_query)


async def update_rating_tag(rating_tag_id: str, params: UpdateTagsRequest) -> dict[str, Any]:
    """
    Updates a rating tag in the database.

    Args:]
        rating_tag_id: A string representing the id of the rating tag to update.
        params: A `UpdateTagsRequest` object containing the talent tag's information.

    Returns:
        A dictionary containing the updated talent tag's information.

    Raises:
        HTTPException: If a rating tag with the same name does not exist.
    """
    rating_tag_exists = await core_service.read_one(Collections.RATING_TAGS, data_filter={'_id': rating_tag_id})

    if not rating_tag_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_RATING_TAG_NOT_FOUND)

    rating_tag = UpdateTagsDB(name=params.name).model_dump(exclude_none=True)

    return await core_service.update_one(Collections.RATING_TAGS, data_filter={'_id': params.id}, update={'$set': rating_tag})


async def delete_rating_tag(rating_tag_id: str) -> dict[str, Any]:
    """
    Deletes a rating tag in the database.

    Args:
        params: A `UpdateTagsRequest` object containing the talent tag's information.

    Returns:
        A dictionary containing the deleted talent tag's information.

    Raises:
        HTTPException: If a rating tag with the same name does not exist.
    """
    rating_tag_exists = await core_service.read_one(Collections.RATING_TAGS, data_filter={'_id': rating_tag_id}, options={'_id': 1})

    if not rating_tag_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_RATING_TAG_NOT_FOUND)

    await core_service.delete_one(Collections.RATING_TAGS, data_filter={'_id': rating_tag_id})

    return {'message': 'Tag deleted successfully'}
