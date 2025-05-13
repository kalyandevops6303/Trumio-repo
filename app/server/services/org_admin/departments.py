from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.invitations import CreatedBy
from app.server.models.org_admin.department import DepartmentCreateAndInvitationRequest, DepartmentCreateDB, DepartmentCreateRequestDB
from app.server.models.org_admin.invitations import EmailRole, OrganisationUserInvitationRequest
from app.server.services import validations
from app.server.services.org_admin.invitations import invite_organisation_user
from app.server.static import enums
from app.server.static.collections import Collections


async def get_all_departments_paginated(page: int = 1, page_size: int = 10, _token: dict[str, Any] = None) -> dict[str, Any]:
    existing_user = await validations.check_user(_token['user_id'])
    existing_client = await validations.check_client(existing_user['_id'])
    is_corporate_admin = await validations.check_corporate_admin_role_in_user(existing_user)
    aggregate_query: list[dict[str, Any]] = []
    if is_corporate_admin:
        aggregate_query = [{'$match': {'org_slug_id': existing_client['org_slug_id'], 'status': enums.OrganizationUnitStatus.ACTIVE}}]
    else:
        aggregate_query = [
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': f'{existing_user["_id"]}'},
                    'pipeline': [
                        {
                            '$match': {'$expr': {'$eq': ['$$user_id', '$assigned_to.entity_id']}, 'org_unit.unit_type': 'department', 'status': enums.OrganizationUnitStatus.ACTIVE}
                        },  # Match user_id from the outer scope  # Filter by org_unit type
                        {
                            # Join with the DEPARTMENTS collection
                            '$lookup': {'from': Collections.DEPARTMENT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'department_details'}
                        },
                        {
                            # Unwind the department_details array (assuming one department per scope entry)
                            '$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}  # Keep scopes even if department lookup fails (optional)
                        },
                        {
                            '$project': {
                                'department_id': 'department_details._id',
                                'created_at': 'department_details.created_at',
                                'updated_at': 'department_details.updated_at',
                                'is_deleted': 'department_details.is_deleted',
                                'department_name': 'department_details.department_name',
                                'department_identifier': 'department_details.department_identifier',
                                'created_by': 'department_details.created_by',
                                'status': 'department_details.status',
                                'org_slug_id': 'department_details.org_slug_id',
                            }
                        },
                    ],
                    'as': 'department_details',  # Rename the output array field
                }
            },
            {'$unwind': '$department_details'},
        ]

    return await core_service.query_read(Collections.DEPARTMENT, aggregate_query, page, page_size, paging_data=True)


async def _validate_create_department_request(department_list: list[DepartmentCreateRequestDB], existing_client: dict[str, Any]):
    existing_departments = await core_service.read_many(Collections.DEPARTMENT, data_filter={'name': {'$in': [department.department_name for department in department_list]}})

    if existing_departments:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Departments already exists')

    return [
        DepartmentCreateDB(
            department_name=department.department_name,
            department_identifier=department.department_identifier,
            org_slug_id=existing_client['org_slug_id'],
            created_by=CreatedBy(entity_id=existing_client['user_id'], entity_type=enums.Role.CLIENT).model_dump(),
        ).model_dump(exclude_none=True)
        for department in department_list
    ]


async def create_org_departments(department_list: list[DepartmentCreateRequestDB], existing_client: dict[str, Any]):

    create_dept_requests = await _validate_create_department_request(department_list, existing_client)

    dept_ids = await core_service.create_many(Collections.DEPARTMENT, data=create_dept_requests)

    return dept_ids.get('ids', [])


async def create_department_and_invitation(params: DepartmentCreateAndInvitationRequest, token: dict[str, Any]):
    try:
        created_department_ids = []
        existing_client = await validations.check_client_with_app_roles(token['user_id'])
        department_to_create = [department for department in params.department_list if isinstance(department, DepartmentCreateRequestDB)]
        created_department_ids = await create_org_departments(department_to_create, existing_client) if department_to_create else []

        if not params.list_of_email_role:
            return {'message': 'Department created successfully!'}

        depts_for_invitation = [department for department in params.department_list if not isinstance(department, DepartmentCreateRequestDB)] + created_department_ids

        organisation_invitation_request = OrganisationUserInvitationRequest(
            list_of_email_role=[EmailRole(email=email_role.email, app_role=email_role.app_role, list_of_department_id=depts_for_invitation) for email_role in params.list_of_email_role],
            bulk_upload_id=params.bulk_upload_id,
        )

        await invite_organisation_user(organisation_invitation_request, token['user_id'])

    except HTTPException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail) from e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)) from e

    return {'message': 'Department created and users invited successfully'}
