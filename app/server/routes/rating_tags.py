from typing import Any

from fastapi import APIRouter, Depends, Query

from app.server.models.rating_tags import CreateTagsRequest, UpdateTagsRequest
from app.server.services import rating_tags
from app.server.static.enums import Entity, Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/tags/create', summary='Creates a new tag')
async def create_rating_tag(params: CreateTagsRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new tag.

    Args:
        params (CreateTagsRequest): The parameters for creating a tag.
        _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The token for authentication.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the created tag.
    """
    data = await rating_tags.create_rating_tag(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/tags/batch-create', summary='Creates a new batch of tags')
async def create_rating_tag_batch(params: list[CreateTagsRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await rating_tags.create_rating_tag_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/tags/all', summary='Gets all tags')
async def get_all_rating_tags() -> list[dict[str, Any]]:
    return await rating_tags.get_all_rating_tags()


@router.get('/tags/filter', summary='Gets all tags')
async def get_all_rating_tags_filtered(tag_for: Entity = Query(default=Entity.TALENT, alias='tag_for')) -> list[dict[str, Any]]:
    return await rating_tags.get_all_rating_tags_filtered(tag_for)


@router.put('/tags/{tag_id}', summary='Updates a tag')
async def update_tag(tag_id: str, params: UpdateTagsRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await rating_tags.update_rating_tag(tag_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/tags/{tag_id}', summary='Deletes a tag')
async def delete_tag(tag_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await rating_tags.delete_rating_tag(tag_id)
    return {'status': 'SUCCESS', 'data': data}
