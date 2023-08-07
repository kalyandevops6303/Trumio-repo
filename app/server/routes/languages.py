from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.languages import LanguageCreateRequest, LanguageUpdateRequest
from app.server.services import languages
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/language/create', summary='Creates a new language')
async def create_language(params: LanguageCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await languages.create_language(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/language/batch-create', summary='Crateas a batch of languages')
async def create_lanuage_batch(params: list[LanguageCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await languages.create_language_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/language/all', summary='Gets all languages')
async def get_all_language() -> dict[str, Any]:
    data = await languages.get_all_language()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/language/paginated', summary='Gets all language in paginated form')
async def get_all_language_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await languages.get_all_language_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/language/update/{language_id}', summary='Updates a language')
async def update_language(language_id: str, params: LanguageUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await languages.update_language(language_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/language/delete/{language_id}', summary='Deletes a language')
async def delete_language(language_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await languages.delete_language(language_id)
    return {'status': 'SUCCESS', 'data': data}
