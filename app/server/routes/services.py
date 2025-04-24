from typing import Any, Optional

from fastapi import APIRouter

from app.response_schemas import services_response
from app.server.services import services

router = APIRouter()


# @router.post('/services/create', summary='Creates a new service', deprecated=True)
# async def create_service(params: ServiceCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Creates a new service.

#     Args:
#         params (ServiceCreateRequest): The parameters for creating the service.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]]))): The JWT authentication token.

#     Returns:
#         dict[str, Any]: The dictionary containing the 'data' and 'status' of the created service.
#     """
#     data = await services.create_service(params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.post('/services/batch-create', summary='Crateas a batch of services', deprecated=True)
# async def create_service_batch(params: list[ServiceCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Create a batch of services.

#     Parameters:
#         params (list[ServiceCreateRequest]): A list of service creation requests.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authentication token. Defaults to None.

#     Returns:
#         dict[str, Any]: A dictionary containing the created service data and the status.
#     """
#     data = await services.create_service_batch(params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.get('/services/all', summary='Gets all services', deprecated=True)
# async def get_all_service() -> dict[str, Any]:
#     """
#     Gets all services.

#     Returns:
#         dict[str, Any]: A dictionary containing the data and status of the operation.
#     """
#     data = await services.get_all_service()
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/services/paginated', summary='Gets all services in paginated form', responses=services_response.json_response_schemas['services_paginated_response_schema.json'])
async def get_all_service_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all services in paginated form.

    Parameters:
        page (int): The page number to retrieve. Defaults to 1.
        page_size (int): The number of items per page. Defaults to 10.
        search_query (Optional[str]): The search query to filter services. Defaults to None.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved data and the status.
    """
    data = await services.get_all_service_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.put('/services/update/{service_id}', summary='Updates a service', deprecated=True)
# async def update_service(service_id: str, params: ServiceUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Updates a service.

#     Args:
#         service_id (str): The ID of the service to update.
#         params (ServiceUpdateRequest): The updated parameters for the service.
#         _token (Depends): The JWT authentication token. Defaults to Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN])).

#     Returns:
#         dict[str, Any]: A dictionary containing the updated service data and status.
#     """
#     data = await services.update_service(service_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/services/delete/{service_id}', summary='Deletes a service', deprecated=True)
# async def delete_service(service_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     """
#     Deletes a service.

#     Parameters:
#         service_id (str): The ID of the service to be deleted.
#         _token (Depends): The token for authentication. Defaults to JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]).

#     Returns:
#         dict[str, Any]: A dictionary containing the deleted service data and status.
#     """
#     data = await services.delete_service(service_id)
#     return {'data': data, 'status': 'SUCCESS'}
