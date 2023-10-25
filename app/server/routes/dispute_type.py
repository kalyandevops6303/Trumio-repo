from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.dispute_type import DisputeTypeCreateRequest, DisputeTypeUpdateRequest
from app.server.services import dispute_type
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/dispute-type/create', summary='Creates a new dispute type')
async def create_dispute_type(params: DisputeTypeCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new dispute type.

    Args:
        params (DisputeTypeCreateRequest): The request parameters for creating a dispute type.
        _token (Depends): The token required for authentication. Defaults to JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]).

    Returns:
        dict[str, Any]: The dictionary containing the data and status of the created dispute type.
    """
    data = await dispute_type.create_dispute_type(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.post('/dispute-type/batch-create', summary='Crateas a batch of dispute-type')
async def create_dispute_type_batch(params: list[DisputeTypeCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a batch of dispute-type.

    Args:
        params (list[DisputeTypeCreateRequest]): A list of dispute type create requests.
        _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The authorization token.

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the operation.
    """
    data = await dispute_type.create_dispute_type_batch(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/dispute-type/all', summary='Gets all dispute-type')
async def get_all_dispute_types() -> dict[str, Any]:
    """
    Retrieves all dispute types.

    Returns:
        dict[str,Any]: A dictionary containing the data and status of the operation.
    """
    data = await dispute_type.get_all_dispute_type()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/dispute-type/paginated', summary='Gets all dispute-type in paginated form')
async def get_all_dispute_types_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all dispute types in paginated form.

    Args:
        page (int): The page number to retrieve (default: 1).
        page_size (int): The number of items per page (default: 10).
        search_query (str, optional): An optional search query to filter the results.

    Returns:
        dict[str, Any]: A dictionary containing the retrieved data and the status of the operation.
    """
    data = await dispute_type.get_all_dispute_type_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/dispute-type/update/{dispute_type_id}', summary='Updates a dispute type')
async def update_dispute_type(dispute_type_id: str, params: DisputeTypeUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Updates a dispute type.

    Args:
        dispute_type_id (str): The ID of the dispute type.
        params (DisputeTypeUpdateRequest): The parameters for updating the dispute type.
        _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))): The token for authentication.

    Returns:
        dict[str, Any]: A dictionary containing the updated data and the status.
    """
    data = await dispute_type.update_dispute_type(dispute_type_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/dispute-type/delete/{dispute_type_id}', summary='Deletes a service')
async def delete_dispute_type(dispute_type_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Deletes a service.

    Args:
        dispute_type_id (str): The ID of the dispute type.

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the deletion.
    """
    data = await dispute_type.delete_dispute_type(dispute_type_id)
    return {'data': data, 'status': 'SUCCESS'}
