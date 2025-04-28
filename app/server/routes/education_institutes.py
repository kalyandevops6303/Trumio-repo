from typing import Any, Optional

from fastapi import APIRouter

from app.response_schemas import education_institute_data
from app.server.services import education_institutes

router = APIRouter()


# @router.post('/institute/create', summary='Creates a new institute', deprecated=True)
# async def create_education_institute(params: InstituteCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.create_education_institute(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/institute/batch-create', summary='Crateas a batch of education institutes', deprecated=True)
# async def create_education_institute_batch(params: list[InstituteCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.create_education_institute_batch(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/institute/all', summary='Gets all institutes', deprecated=True)
# async def get_all_education_institutes() -> dict[str, Any]:
#     data = await education_institutes.get_all_education_institutes()
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/institute/paginated', summary='Gets all education instute in paginated form', responses=education_institute_data.json_response_schemas['institute_paginated_response_schema.json'])
async def get_all_education_institutes_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await education_institutes.get_all_education_institutes_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.put('/institute/update/{institute_id}', summary='Updates an institute', deprecated=True)
# async def update_education_institute(institute_id: str, params: InstituteUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.update_education_institute(institute_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/institute/delete/{institute_id}', summary='Deletes an institute', deprecated=True)
# async def delete_education_institute(institute_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.delete_education_institute(institute_id)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/education/create', summary='Creates a new education', deprecated=True)
# async def create_education(params: EducationCreateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.create_education(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.post('/education/batch-create', summary='Crateas a batch of education', deprecated=True)
# async def create_education_batch(params: list[EducationCreateRequest], _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.create_education_batch(params)
#     return {'status': 'SUCCESS', 'data': data}


# @router.get('/education/all', summary='Gets all educations', deprecated=True)
# async def get_all_education() -> dict[str, Any]:
#     data = await education_institutes.get_all_education()
#     return {'data': data, 'status': 'SUCCESS'}


@router.get('/education/paginated', summary='Gets all education in paginated form', responses=education_institute_data.json_response_schemas['education_paginated_response_schema.json'])
async def get_all_education_paginated(page: int = 1, page_size: int = 10, search_query: Optional[str] = None) -> dict[str, Any]:
    data = await education_institutes.get_all_education_paginated(page=page, page_size=page_size, search_query=search_query)
    return {'data': data, 'status': 'SUCCESS'}


# @router.put('/education/update/{education_id}', summary='Updates an education', deprecated=True)
# async def update_education(education_id: str, params: EducationUpdateRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.update_education(education_id, params)
#     return {'data': data, 'status': 'SUCCESS'}


# @router.delete('/education/delete/{education_id}', summary='Deletes an education', deprecated=True)
# async def delete_education(education_id: str, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]))) -> dict[str, Any]:
#     data = await education_institutes.delete_education(education_id)
#     return {'status': 'SUCCESS', 'data': data}
