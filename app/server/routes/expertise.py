from typing import Any, Optional

from fastapi import APIRouter

from app.response_schemas import expertise_data
from app.server.services import expertise

router = APIRouter()


# @router.post('/skills/create', summary='Creates a new skill', deprecated=True)
# async def create_education_skill(params: SkillsCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.create_skill(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/skills/batch-create', summary='Crateas a batch of skills', deprecated=True)
# async def create_skills_batch(params: list[SkillsCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.create_skill_batch(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/skills/all', summary='Gets all skills', deprecated=True)
# async def get_all_institute() -> dict[str, Any]:
#     data = await expertise.get_all_skills()
#     return {'data': data, 'status': 'SUCCESS'}


# @router.post('/skills/search-by-name', summary='Searches skills by name', deprecated=True)
# async def search_skills_by_name(skills: list[str] = Body(default=[]), _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.search_skills_by_name(skills)
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/skills/paginated', summary='Gets all skills in paginated form', responses=expertise_data.json_response_schemas['skills_paginated_response_schema.json'])
async def get_all_skills_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await expertise.get_all_skills_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.put('/skills/update/{skill_id}', summary='Updates a skill', deprecated=True)
# async def update_education_institute(skill_id: str, params: SkillsUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.update_skill(skill_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/skills/delete/{skill_id}', summary='Deletes a skill', deprecated=True)
# async def delete_education_institute(skill_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.delete_skill(skill_id)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/tools/create', summary='Creates a new tools', deprecated=True)
# async def create_tools(params: ToolsCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.create_tool(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/tools/search-by-name', summary='Searches tools by name', deprecated=True)
# async def search_tools_by_name(tools: list[str] = Body(default=[]), _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.search_tools_by_name(tools)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.post('/tools/batch-create', summary='Crateas a batch of tools', deprecated=True)
# async def create_tools_batch(params: list[ToolsCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.create_tool_batch(params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.get('/tools/all', summary='Gets all tools', deprecated=True)
# async def get_all_tools() -> dict[str, Any]:
#     data = await expertise.get_all_tools()
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/tools/paginated', summary='Gets all tools in paginated form', responses=expertise_data.json_response_schemas['tools_paginated_response_schema.json'])
async def get_all_tools_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await expertise.get_all_tools_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.put('/tools/update/{tool_id}', summary='Updates a tool', deprecated=True)
# async def update_tools(tool_id: str, params: ToolsUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.update_tool(tool_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/tools/delete/{tool_id}', summary='Deletes a tool', deprecated=True)
# async def delete_tools(tool_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.delete_tool(tool_id)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/certificates/create', summary='Creates a new certificate', deprecated=True)
# async def create_certificate(params: CertificateCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.create_certificate(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/certificates/batch-create', summary='Crateas a batch of certificates', deprecated=True)
# async def create_certificate_batch(params: list[CertificateCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.create_certificate_batch(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/certificates/all', summary='Gets all certificates', deprecated=True)
# async def get_all_certificates() -> dict[str, Any]:
#     data = await expertise.get_all_certificates()
#     return {'data': data, 'status': 'SUCCESS'}


# @router.get('/certificates/paginated', summary='Gets all certificates in paginated form', deprecated=True)
# async def get_all_certificates_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
#     data = await expertise.get_all_certificates_paginated(page=page, page_size=page_size, search_query=search_query)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.put('/certificates/update/{certificate_id}', summary='Updates a certificate', deprecated=True)
# async def update_certificate(certificate_id: str, params: CertificateUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.update_certificate(certificate_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/certificates/delete/{certificate_id}', summary='Deletes a certificate', deprecated=True)
# async def delete_certificate(certificate_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await expertise.delete_certificate(certificate_id)
#     return {'status': 'SUCCESS', 'data': data}
