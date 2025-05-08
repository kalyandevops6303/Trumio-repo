from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.department import DepartmentCreateDB, DepartmentCreateRequest
from app.server.services import validations
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils.schema_util import ObjectId


async def create_department(params: DepartmentCreateRequest, user_id: ObjectId):
    """
    Creates a new department in the database. Organization is inferred from the user's client info.

    Args:
        params: A `DepartmentCreateRequest` object containing the department's information.
        user_id: The ID of the user.

    Returns:
        A dictionary containing the newly created department's information.

    Raises:
        HTTPException: If user not found, not a Corporate Admin, or department with same name exists.
    """

    # Check if user is a corporate admin
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')

    is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)
    if not is_corporate_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

    # Get user's client info to determine organization
    client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    if not client_info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client information not found')

    org_slug_id = client_info['org_slug_id']
    if not org_slug_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

    department = params.model_dump(exclude_none=True)
    department['org_slug_id'] = org_slug_id

    department_exists = await core_service.read_one(Collections.DEPARTMENTS, data_filter={'department_name': params.department_name, 'org_slug_id': org_slug_id}, options={'_id': 1})

    if department_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_DEPARTMENT_ALREADY_EXISTS)

    department['created_by'] = {'entity_type': enums.Entity.CORPORATE_ADMIN, 'entity_id': user_id}

    department_to_create = DepartmentCreateDB(**department)
    created_department = await core_service.create_one(Collections.DEPARTMENTS, department_to_create.model_dump())

    return created_department


async def get_all_departments_paginated(user_id: ObjectId, page: int = 1, page_size: int = 10, include_details: bool = True) -> dict[str, Any]:
    """
    Lists departments based on user role:
    - Corporate Admin: All departments in their organization
    - Department Admin: Only departments they are assigned to

    Args:
        user_id: The ID of the user
        page: The page number to retrieve
        page_size: The number of items per page
        include_details: When True, includes department details like users, talents, projects counts

    Returns:
        A dictionary with departments and pagination data
    """
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')

    # Verify user has appropriate role
    is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)
    is_department_admin = await validations.check_user_has_role(existing_user, enums.Role.DEPARTMENT_ADMIN)

    if not (is_corporate_admin or is_department_admin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have required admin privileges')

    # Details pipeline - only include if requested
    details_pipeline_stages: list[dict[str, Any]] = []
    if include_details:
        details_pipeline_stages = [
            {
                '$lookup': {
                    'from': 'user_organization_scope',
                    'let': {'department_id': '$_id'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {'$and': [{'$eq': ['$org_unit.unit_type', 'department']}, {'$eq': ['$org_unit.unit_id', '$$department_id']}, {'$eq': ['$assigned_to.entity_type', 'CLIENT']}]}
                            }
                        },
                        {'$lookup': {'from': 'client_info', 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'client_details_arr'}},
                        {'$unwind': {'path': '$client_details_arr', 'preserveNullAndEmptyArrays': True}},
                        {'$lookup': {'from': 'users', 'localField': 'client_details_arr.user_id', 'foreignField': '_id', 'as': 'user_details_arr'}},
                        {'$unwind': {'path': '$user_details_arr', 'preserveNullAndEmptyArrays': True}},
                        {'$lookup': {'from': 'app_roles_md', 'localField': 'user_details_arr.app_roles', 'foreignField': '_id', 'as': 'role_details_arr'}},
                        {'$match': {'role_details_arr.name': {'$in': ['DEPARTMENT_ADMIN', 'PROJECT_ADVISOR']}}},
                        {'$project': {'_id': 0, 'first_name': '$client_details_arr.first_name', 'last_name': '$client_details_arr.last_name', 'image_uri': '$client_details_arr.image_uri'}},
                    ],
                    'as': 'department_users',
                }
            },
            {'$addFields': {'user_count': {'$size': '$department_users'}}},
            {
                '$lookup': {
                    'from': 'user_organization_scope',
                    'let': {'department_id': '$_id'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$and': [
                                        {'$eq': ['$org_unit.unit_type', 'department']},
                                        {'$eq': ['$org_unit.unit_id', '$$department_id']},
                                        {'$eq': ['$assigned_to.entity_type', 'TALENT']},
                                        {'$eq': ['$status', 'ACTIVE']},
                                    ]
                                }
                            }
                        },
                        {'$count': 'count'},
                    ],
                    'as': 'talent_assignments',
                }
            },
            {'$addFields': {'talent_count': {'$ifNull': [{'$first': '$talent_assignments.count'}, 0]}}},
            {
                '$lookup': {
                    'from': 'flextern_projects',
                    'let': {'department_id': '$_id'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$department_id', '$$department_id']}]}}}, {'$count': 'count'}],
                    'as': 'project_count',
                }
            },
            {'$addFields': {'project_count': {'$ifNull': [{'$first': '$project_count.count'}, 0]}}},
        ]

    base_projection: dict[str, Any] = {'$project': {'department_name': 1, 'department_identifier': 1, 'status': 1, '_id': 1, 'org_slug_id': 1, 'created_at': {'$toDate': '$created_at'}}}

    if include_details:
        base_projection['$project'].update({'department_admins': '$department_users', 'user_count': 1, 'talent_count': 1, 'project_count': 1})

    # Initialize pipeline variable
    pipeline: list[dict[str, Any]] = []

    # For corporate admin, show all departments in organization
    if is_corporate_admin:
        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client information not found')

        org_slug_id = client_info.get('org_slug_id')
        if not org_slug_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

        pipeline = [{'$match': {'org_slug_id': org_slug_id}}]

        # Query from the DEPARTMENTS collection
        collection = Collections.DEPARTMENTS
    else:
        # For department admin, start from users collection
        pipeline = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': 'user_organization_scope', 'localField': '_id', 'foreignField': 'assigned_to.entity_id', 'as': 'user_scopes'}},
            {'$unwind': '$user_scopes'},
            {'$match': {'user_scopes.org_unit.unit_type': 'department'}},
            {'$lookup': {'from': 'department', 'localField': 'user_scopes.org_unit.unit_id', 'foreignField': '_id', 'as': 'department_details_arr'}},
            {'$unwind': {'path': '$department_details_arr', 'preserveNullAndEmptyArrays': True}},
            {'$replaceRoot': {'newRoot': '$department_details_arr'}},
        ]

        # Query from the USERS collection
        collection = Collections.USERS

    # Add details pipeline if requested (common for both cases)
    if include_details:
        for stage in details_pipeline_stages:
            pipeline.append(stage)

    # Add projection (common for both cases)
    pipeline.append(base_projection)

    # Execute query with the appropriate collection
    return await core_service.query_read(collection, aggregate=pipeline, page=page, page_size=page_size, paging_data=True)


async def toggle_department_status(department_id: ObjectId, user_id: ObjectId):

    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    # Check if user is a corporate admin
    is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)

    if not is_corporate_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

    client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
    if not client_info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client information not found')

    org_slug_id = client_info.get('org_slug_id')
    if not org_slug_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

    department = await core_service.read_one(Collections.DEPARTMENTS, data_filter={'_id': department_id})
    if not department:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Department not found')

    if str(org_slug_id) != str(department['org_slug_id']):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='You can only update departments in your organization')

    # Toggle the department status
    if department['status'] == enums.DepartmentStatus.ACTIVE.value:
        await core_service.update_one(Collections.DEPARTMENTS, data_filter={'_id': department_id}, update={'$set': {'status': enums.DepartmentStatus.INACTIVE.value}})
    else:
        await core_service.update_one(Collections.DEPARTMENTS, data_filter={'_id': department_id}, update={'$set': {'status': enums.DepartmentStatus.ACTIVE.value}})

    updated_department_status = {enums.DepartmentStatus.ACTIVE.value if department['status'] == enums.DepartmentStatus.INACTIVE.value else enums.DepartmentStatus.INACTIVE.value}
    return {'message': f'Department {department["department_name"]} status updated successfully to {updated_department_status}'}
