from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.response_schemas import company_industry_data
from app.server.models.company_industry import CompanyIndustryCreateRequest, CompanyIndustryUpdateRequest
from app.server.services import company_industry
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/company-industry/create', summary='Creates a new company-industry')
async def create_industry(params: CompanyIndustryCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a new company-industry.

    Args:
        params (CompanyIndustryCreateRequest): The parameters for creating a new company-industry.
        _token (Depends): The authentication token required for authorization.

    Returns:
        dict[str, Any]: A dictionary containing the status of the operation and the created data.
    """
    data = await company_industry.create_industry(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/company-industry/batch-create', summary='Crateas a batch of company-industries')
async def create_industry_batch(params: list[CompanyIndustryCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Creates a batch of company-industries.

    Args:
        params (List[CompanyIndustryCreateRequest]): A list of company-industry create requests.
        _token (Any): The JWT authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the status and data of the batch creation.
    """
    data = await company_industry.create_industry_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/company-industry/all', summary='Gets all company-industries')
async def get_all_industry() -> dict[str, Any]:
    """
    Retrieves all company-industries.

    Returns:
        dict[str, Any]: The data and status of the operation.
    """
    data = await company_industry.get_all_industry()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/company-industry/paginated', summary='Gets all company industries in paginated form', responses=company_industry_data.json_response_schemas['industry_paginated_response_schema.json'])
async def get_all_industry_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves all company industries in paginated form.

    Args:
        page: The page number to retrieve. Defaults to 1.
        page_size: The number of items per page. Defaults to 10.
        search_query: An optional search query to filter the results. Defaults to None.
    Returns:
        dict[str,Any]: A dictionary containing the retrieved data and its status.
    """
    data = await company_industry.get_all_industry_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/company-industry/update/{industry_id}', summary='Updates a company-industry')
async def update_industry(industry_id: str, params: CompanyIndustryUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Updates a company-industry.

    Args:
        industry_id (str): The ID of the industry to be updated.
        params (CompanyIndustryUpdateRequest): The updated parameters for the industry.
        _token (Depends(JWTAuthUser)): The authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the updated data and the status.
    """
    data = await company_industry.update_industry(industry_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/company-industry/delete/{industry_id}', summary='Deletes a company-industry')
async def delete_industry(industry_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Deletes a company-industry.

    Args:
        industry_id: The ID of the industry to delete.
        _token: The token used for authentication. Defaults to the token obtained from JWTAuthUser with the roles Talent, Client, and Super Admin.
    Returns:
        A dictionary containing the status and data of the deletion process.
    """
    data = await company_industry.delete_industry(industry_id)
    return {'status': 'SUCCESS', 'data': data}
