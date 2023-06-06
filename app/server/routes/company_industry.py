from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.company_industry import CompanyIndustryCreateRequest, CompanyIndustryUpdateRequest
from app.server.services import company_industry
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/company-industry/create', summary='Creates a new company-industry')
async def create_company_industry(params: CompanyIndustryCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.create_industry(params)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/company-industry/batch-create', summary='Crateas a batch of company-industries')
async def create_lanuage_batch(params: list[CompanyIndustryCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.create_industry_batch(params)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/company-industry/all', summary='Gets all company-industries')
async def get_all_language() -> dict[str, Any]:
    data = await company_industry.get_all_industry()
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/company-industry/update', summary='Updates a company-industry')
async def update_language(params: CompanyIndustryUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.update_industry(params)
    return {'data': data, 'status': 'SUCCESS'}


@router.delete('/company-industry/delete/{industry_id}', summary='Deletes a company-industry')
async def delete_language(industry_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
    data = await company_industry.delete_industry(industry_id)
    return {'status': 'SUCCESS', 'data': data}
