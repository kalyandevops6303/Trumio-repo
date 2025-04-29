from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.department import DepartmentCreateDB, DepartmentCreateRequest
from app.server.services import validations
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils.token_util import JWTAuthUser


async def create_department(params: DepartmentCreateRequest, token: JWTAuthUser):
    """
    Creates a new department in the database. Organization is inferred from the user's client info.

    Args:
        params: A `DepartmentCreateRequest` object containing the department's information.
        token: The JWT token containing the user information.

    Returns:
        A dictionary containing the newly created department's information.

    Raises:
        HTTPException: If user not found, not a Corporate Admin, or department with same name exists.
    """
    user_id = token['user_id']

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


async def list_departments(token: JWTAuthUser):
    """
    Lists departments based on user role:
    - Corporate Admin: All departments in their organization
    - Department Admin: Only departments they are assigned to

    Args:
        token: The JWT token containing the user information.

    Returns:
        A list of departments appropriate to the user's role.
    """
    user_id = token['user_id']
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')

    # Check if user is a corporate admin
    is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)
    is_department_admin = await validations.check_user_has_role(existing_user, enums.Role.DEPARTMENT_ADMIN)

    if not (is_corporate_admin or is_department_admin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have required admin privileges')

    # For corporate admin, show all departments in organization
    if is_corporate_admin:
        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client information not found')

        org_slug_id = client_info.get('org_slug_id')
        if not org_slug_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

        departments = await core_service.read_many(Collections.DEPARTMENTS, data_filter={'org_slug_id': org_slug_id})

    # For department admin, show only assigned departments
    else:
        pipeline: list[dict[str, Any]] = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': 'user_organization_scope', 'localField': '_id', 'foreignField': 'assigned_to.entity_id', 'as': 'userScopes'}},
            {'$unwind': '$userScopes'},
            {'$match': {'userScopes.org_unit.unit_type': 'department', 'userScopes.status': 'ACTIVE'}},
            {'$lookup': {'from': 'department', 'localField': 'userScopes.org_unit.unit_id', 'foreignField': '_id', 'as': 'departmentDetailsArr'}},
            {'$unwind': {'path': '$departmentDetailsArr', 'preserveNullAndEmptyArrays': True}},
            {'$replaceRoot': {'newRoot': '$departmentDetailsArr'}},
            {'$project': {'department_name': 1, 'department_identifier': 1, 'status': 1, '_id': 1}},
        ]

        departments = await core_service.query_read(Collections.USERS, aggregate=pipeline)

    if not departments:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='No departments found')

    return departments
