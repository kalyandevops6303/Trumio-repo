from fastapi import HTTPException, status

from app.server.database import core_data as core_service
from app.server.models.cohort import CohortCreateDB
from app.server.static.collections import Collections


async def _validate_cohort_data(create_requests: list[CohortCreateDB]) -> list[CohortCreateDB]:
    """
    Validates the cohort data against the database.

    Raises:
        HTTPException: If the cohort data is invalid.
    """
    skill_ids = {create_request.skills for create_request in create_requests}
    existing_skills = await core_service.read_many(Collections.SKILLS, {'_id': {'$in': list(skill_ids)}})
    if len(existing_skills) != len(skill_ids):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Skill(s) with id {skill_ids - {skill["_id"] for skill in existing_skills}} not found')
    assessment_ids = {create_request.pre_assessment for create_request in create_requests} | {create_request.post_assessment for create_request in create_requests}
    existing_assessments = await core_service.read_many(Collections.ASSESSMENTS, {'_id': {'$in': list(assessment_ids)}})
    if len(existing_assessments) != len(assessment_ids):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Assessment(s) with id {assessment_ids - {assessment["_id"] for assessment in existing_assessments}} not found')
    return create_requests


async def create_cohorts(create_requests: list[CohortCreateDB]) -> list[str]:
    """
    Creates cohorts from the given requests.

    Args:
        create_requests (list[CohortCreateDB]): The list of cohort creation requests.

    Returns:
        list[str]: The list of created cohort ids.

    Raises:
        HTTPException: If the cohort creation fails.
    """
    create_requests = await _validate_cohort_data(create_requests)
    create_cohort_objects = [CohortCreateDB(**create_request.model_dump()).model_dump(exclude_none=True) for create_request in create_requests]

    cohort_ids = await core_service.create_many(Collections.COHORT, create_cohort_objects)
    return cohort_ids.get('ids', [])
