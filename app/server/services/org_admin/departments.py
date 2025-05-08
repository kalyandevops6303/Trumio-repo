from typing import Any

import app.server.database.core_data as core_service
from app.server.services import validations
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
