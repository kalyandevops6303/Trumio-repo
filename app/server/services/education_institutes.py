from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.education_institutes import (
    EducationCreateDB,
    EducationCreateRequest,
    EducationUpdateDB,
    EducationUpdateRequest,
    InstituteCreateDB,
    InstituteCreateRequest,
    InstituteUpdateDB,
    InstituteUpdateRequest,
)
from app.server.static import localization
from app.server.static.collections import Collections


async def create_education_institute(params: InstituteCreateRequest):
    """
    Creates a new education institute in the database.

    Args:
        params: A `InstituteCreateRequest` object containing the education institute's information.

    Returns:
        A dictionary containing the newly created education institute's information.

    Raises:
        HTTPException: If a education institute with the same name already exists.
    """

    education_institute = params.dict(exclude_none=True)

    education_institute_exists = await core_service.read_one(Collections.EDUCATION_INSTITUTES, data_filter={'name': params.name}, options={'_id': 1})

    if education_institute_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_ALREADY_EXISTS)

    education_institute_to_create = InstituteCreateDB(**education_institute)

    await core_service.create_one(Collections.EDUCATION_INSTITUTES, education_institute_to_create)

    return {'message': 'Education institute created successfully!'}


async def create_education_institute_batch(params: list[InstituteCreateRequest]):
    """
    Creates a batch of education institutes objects in the database.

    Args:
        params: A list of InstituteCreateRequest objects representing the institutes to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    institutes_name_params = list({institute.name for institute in params})
    institutes_exists = await core_service.read_many(Collections.EDUCATION_INSTITUTES, data_filter={'name': {'$in': institutes_name_params}})
    institutes_exists = [institute['name'] for institute in institutes_exists]
    institutes = [institute for institute in params if institute.name not in institutes_exists]
    # remove duplicate entries present in the request
    institutes_to_create = []
    if len(institutes_name_params) < len(params):
        institutes_name = []
        for institute in institutes:
            institute = institute.dict()
            if institute['name'] not in institutes_name:
                institutes_to_create.append(institute)
                institutes_name.append(institute['name'])
    else:
        institutes_to_create = [institute.dict() for institute in institutes]

    create_institutes = [InstituteCreateDB(**institute).dict() for institute in institutes_to_create]

    await core_service.create_many(Collections.EDUCATION_INSTITUTES, create_institutes)

    return {'message': 'Education institutes created successfully!'}


async def get_all_education_institutes() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all education institutes from the database.

    Returns:
        A dictionary containing education institute documents.
    """
    return await core_service.read_many(Collections.EDUCATION_INSTITUTES, data_filter={}, options={'_id': 1, 'name': 1})


async def update_education_institute(params: InstituteUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing education institute in the database.

    Args:
        params: A `InstituteUpdateRequest` object containing the education institute's information.

    Returns:
        A dictionary containing the updated education institute's information.

    Raises:
        HTTPException: If the education institute does not exist.
    """

    education_institute_exists = await core_service.read_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': params.id}, options={'_id': 1})

    if not education_institute_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND)

    updated_education_institute = InstituteUpdateDB(name=params.name).dict(exclude_none=True)

    return await core_service.update_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': params.id}, update={'$set': updated_education_institute})


async def delete_education_institute(institute_id: str):
    """
    Deletes an existing education institute from the database.

    Args:
        institute_id: The id of the education institute to be deleted.
    """
    education_institute_exists = await core_service.read_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': institute_id}, options={'_id': 1})

    if not education_institute_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_INSTITUTE_NOT_FOUND)

    await core_service.delete_one(Collections.EDUCATION_INSTITUTES, data_filter={'_id': institute_id})

    return {'message': 'Education institute deleted successfully!'}


async def create_education(params: EducationCreateRequest):
    """
    Creates a new education  in the database.

    Args:
        params: A `EducationCreateRequest` object containing the education's information.

    Returns:
        A dictionary containing the newly created education's information.

    Raises:
        HTTPException: If a education  with the same name already exists.
    """

    education = params.dict(exclude_none=True)

    education_exists = await core_service.read_one(Collections.EDUCATION, data_filter={'degree': params.degree}, options={'_id': 1})

    if education_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_EDUCATION_ALREADY_EXISTS)

    education_to_create = EducationCreateDB(**education)
    await core_service.create_one(Collections.EDUCATION, education_to_create)

    return {'message': 'Education created successfully!'}


async def create_education_batch(params: list[EducationCreateRequest]):
    """
    Creates a batch of education objects in the database.

    Args:
        params: A list of EducationCreateRequest objects representing the educations to be created.

    Returns:
        A dictionary containing the results of the create_many operation.
    """
    education_name_params = list({education.degree for education in params})
    educations_exists = await core_service.read_many(Collections.EDUCATION, data_filter={'degree': {'$in': education_name_params}})
    educations_exists = [institute['degree'] for institute in educations_exists]
    educations = [education for education in params if education.degree not in educations_exists]
    # remove duplicate entries present in the request
    educations_to_create = []
    if len(education_name_params) < len(params):
        educations_name = []
        for education in educations:
            education = education.dict()
            if education['degree'] not in educations_name:
                educations_to_create.append(education)
                educations_name.append(education['degree'])
    else:
        educations_to_create = [education.dict() for education in educations]

    create_educations = [EducationCreateDB(**education).dict() for education in educations_to_create]

    await core_service.create_many(Collections.EDUCATION, create_educations)

    return {'message': 'Education created successfully!'}


async def get_all_education() -> list[dict[str, Any]]:
    """
    Asynchronously reads and returns all education from the database.

    Returns:
        A dictionary containing education documents.
    """
    return await core_service.read_many(Collections.EDUCATION, data_filter={}, options={'_id': 1, 'degree': 1})


async def update_education(params: EducationUpdateRequest) -> dict[str, Any]:
    """
    Updates an existing education  in the database.

    Args:
        params: A `EducationUpdateRequest` object containing the education's information.

    Returns:
        A dictionary containing the updated education's information.

    Raises:
        HTTPException: If the education  does not exist.
    """

    education_exists = await core_service.read_one(Collections.EDUCATION, data_filter={'_id': params.id}, options={'_id': 1})

    if not education_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND)

    updated_education = EducationUpdateDB(degree=params.degree).dict(exclude_none=True)

    return await core_service.update_one(Collections.EDUCATION, data_filter={'_id': params.id}, update={'$set': updated_education})


async def delete_education(education_id: str):
    """
    Deletes an existing education from the database.

    Args:
        education_id: The id of the education to be deleted.
    """
    education_exists = await core_service.read_one(Collections.EDUCATION, data_filter={'_id': education_id}, options={'_id': 1})

    if not education_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_EDUCATION_NOT_FOUND)

    await core_service.delete_one(Collections.EDUCATION, data_filter={'_id': education_id})

    return {'message': 'Education deleted successfully!'}
