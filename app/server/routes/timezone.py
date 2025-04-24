from typing import Any, Optional

from fastapi import APIRouter

from app.response_schemas import timezone_data
from app.server.services import timezone

router = APIRouter()


# @router.post('/timezone/create', summary='Creates a new timezone', deprecated=True)
# async def create_timezone(params: TimezoneCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new timezone.

#     Args:
#         params (TimezoneCreateRequest): The parameters for creating a new timezone.
#         _token (Depends): The JWT authentication token for the user. Defaults to Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN])).

#     Returns:
#         dict[str, Any]: A dictionary containing the created timezone data and the status of the operation.
#     """
#     data = await timezone.create_timezone(params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.post('/timezone/batch-create', summary='Crateas a batch of timezones', deprecated=True)
# async def create_lanuage_batch(params: list[TimezoneCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a batch of timezones.

#     Args:
#         params (List[TimezoneCreateRequest]): A list of timezone create requests.
#         _token (JWTAuthUser): The authentication token.

#     Returns:
#         dict[str, Any]: A dictionary containing the data and status of the operation.
#     """
#     data = await timezone.create_timezone_batch(params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.get('/timezone/all', summary='Gets all timezones', deprecated=True)
# async def get_all_timezone() -> dict[str, Any]:
#     """
#     Gets all timezones.

#     Returns:
#         dict[str, Any]: A dictionary containing the timezone data and status.
#     """
#     data = await timezone.get_all_timezone()
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/timezone/paginated', summary='Gets all timezones in paginated form', responses=timezone_data.json_response_schemas['timezone_paginated_response_schema.json'])
async def get_all_timezone_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all timezones in a paginated form.

    Args:
        page (int, optional): The page number to retrieve. Defaults to 1.
        page_size (int, optional): The number of items per page. Defaults to 10.
        search_query (str, optional): A search query to filter the results. Defaults to None.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved data and the status of the operation.
    """
    data = await timezone.get_all_timezone_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.put('/timezone/update/{timezone_id}', summary='Updates a timezone', deprecated=True)
# async def update_timezone(timezone_id: str, params: TimezoneUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Updates a timezone.

#     Parameters:
#         timezone_id (str): The ID of the timezone to update.
#         params (TimezoneUpdateRequest): The updated timezone information.
#         _token (Depends): The authentication token.

#     Returns:
#         dict[str, Any]: A dictionary containing the updated timezone data and the status of the operation.
#     """
#     data = await timezone.update_timezone(timezone_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/timezone/delete/{timezone_id}', summary='Deletes a timezone', deprecated=True)
# async def delete_timezone(timezone_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Deletes a timezone.

#     Parameters:
#         timezone_id (str): The ID of the timezone to delete.
#         _token (Depends): The token used for authentication. Defaults to JWTAuthUser with roles [Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN].

#     Returns:
#         dict[str, Any]: A dictionary containing the deleted data and the status of the operation.
#     """
#     data = await timezone.delete_timezone(timezone_id)
#     return {'data': data, 'status': 'SUCCESS'}
