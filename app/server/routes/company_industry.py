from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.models.company_industry import CompanyIndustryCreateRequest, CompanyIndustryUpdateRequest
from app.server.services import company_industry
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/company-industry/create', summary='Creates a new company-industry')
async def create_industry(params: CompanyIndustryCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.create_industry(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/company-industry/batch-create', summary='Crateas a batch of company-industries')
async def create_industry_batch(params: list[CompanyIndustryCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.create_industry_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/company-industry/all', summary='Gets all company-industries')
async def get_all_industry() -> dict[str, Any]:
    data = await company_industry.get_all_industry()
    return {'data': data, 'status': 'SUCCESS'}


@router.get('/company-industry/paginated', summary='Gets all company industries in paginated form')
async def get_all_industry_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await company_industry.get_all_industry_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/company-industry/update/{industry_id}', summary='Updates a company-industry')
async def update_industry(industry_id: str, params: CompanyIndustryUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.update_industry(industry_id, params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/company-industry/delete/{industry_id}', summary='Deletes a company-industry')
async def delete_industry(industry_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.delete_industry(industry_id)
    return {'status': 'SUCCESS', 'data': data}
