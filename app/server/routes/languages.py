from typing import Any, Optional

from fastapi import APIRouter

from app.response_schemas import language_data
from app.server.services import languages

router = APIRouter()


# @router.post('/language/create', summary='Creates a new language', deprecated=True)
# async def create_language(params: LanguageCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new language.

#     Args:
#         params (LanguageCreateRequest): The parameters for creating a new language.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]]))): The user token.

#     Returns:
#         dict[str, Any]: The status and data of the created language.
#     """
#     data = await languages.create_language(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/language/batch-create', summary='Crateas a batch of languages', deprecated=True)
# async def create_lanuage_batch(params: list[LanguageCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Create a batch of languages.

#     Args:
#         params (list[LanguageCreateRequest]): A list of LanguageCreateRequest objects containing the data for each language to be created.
#         _token (Depends(JWTAuthUser)): The JWT authentication token. Defaults to the JWTAuthUser decorator with the roles Talent, Client, and Super Admin.

#     Returns:
#         dict[str, Any]: A dictionary containing the status of the operation and the created language data.
#     """
#     data = await languages.create_language_batch(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/language/all', summary='Gets all languages', deprecated=True)
# async def get_all_language() -> dict[str, Any]:
#     """
#     Gets all languages.

#     Returns:
#         dict[str, Any]: A dictionary containing the data and status of the request.
#     """
#     data = await languages.get_all_language()
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/language/paginated', summary='Gets all language in paginated form', responses=language_data.json_response_schemas['language_paginated.json'])
async def get_all_language_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all languages in paginated form.

    Parameters:
        page (int): The page number to retrieve. Default is 1.
        page_size (int): The number of items per page. Default is 10.
        search_query (Optional[str]): A search query to filter the results. Default is None.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved data and the status of the operation.
    """
    data = await languages.get_all_language_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.put('/language/update/{language_id}', summary='Updates a language', deprecated=True)
# async def update_language(language_id: str, params: LanguageUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Updates a language.

#     Args:
#         language_id (str): The ID of the language to update.
#         params (LanguageUpdateRequest): The updated language parameters.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token.

#     Returns:
#         dict[str, Any]: A dictionary containing the updated language data and status.
#     """
#     data = await languages.update_language(language_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/language/delete/{language_id}', summary='Deletes a language', deprecated=True)
# async def delete_language(language_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Deletes a language.

#     Parameters:
#         - language_id (str): The ID of the language to be deleted.
#         - _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token.

#     Returns:
#         - dict[str, Any]: A dictionary containing the status and data of the deletion operation.
#     """
#     data = await languages.delete_language(language_id)
#     return {'status': 'SUCCESS', 'data': data}
