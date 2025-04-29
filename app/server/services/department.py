from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.department import DepartmentCreateDB, DepartmentCreateRequest
from app.server.services import validations
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils.schema_util import ObjectId
from app.server.utils.token_util import JWTAuthUser


async def create_department(params: DepartmentCreateRequest, token: JWTAuthUser):
    """
    Creates a new department in the database.

    Args:
        params: A `DepartmentCreateRequest` object containing the department's information.
        token: The JWT token containing the user information.

    Returns:
        A dictionary containing the newly created department's information.

    Raises:
        HTTPException: If a department with the same name already exists.
    """

    user_id = token['user_id']
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')

    is_corporate_admin = await validations.check_corporate_admin_role_in_user(existing_user)
    if not is_corporate_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

    department = params.model_dump(exclude_none=True)
    department_exists = await core_service.read_one(Collections.DEPARTMENTS, data_filter={'department_name': params.department_name}, options={'_id': 1})

    if department_exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_DEPARTMENT_ALREADY_EXISTS)

    department['created_by'] = {'entity_type': enums.Entity.CLIENT, 'entity_id': token['user_id']}

    department_to_create = DepartmentCreateDB(**department)

    created_department = await core_service.create_one(Collections.DEPARTMENTS, department_to_create.model_dump())

    return created_department


async def list_departments(org_slug_id: ObjectId):
    """
    Lists all departments for a given organization.

    Args:

    Returns:
        A list of departments.
    """
    departments = await core_service.read_many(Collections.DEPARTMENTS, data_filter={'org_slug_id': org_slug_id})
    return departments
