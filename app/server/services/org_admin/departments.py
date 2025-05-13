from typing import Any, Literal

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


async def get_department_users(user_id: str, department_id: str, entity_type: Literal[enums.Role.TALENT, enums.Role.CLIENT], page: int = 1, page_size: int = 10):
    await validations.validate_client_department_access(user_id, department_id)
    department_users_aggregation_query: list[dict[str, Any]] = [
        {
            '$match': {
                'org_unit.unit_id': department_id,
                'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT,
                'is_deleted': False,
                'status': enums.OrganizationUnitStatus.ACTIVE,
                'assigned_to.entity_type': entity_type,
            }
        }
    ]
    if entity_type == enums.Role.TALENT:
        department_users_aggregation_query.extend(
            [
                {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
                {'$unwind': {'path': '$talent_details', 'preserveNullAndEmptyArrays': True}},
                {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
                {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
                {
                    '$project': {
                        'user_id': '$talent_details.user_id',
                        'first_name': '$talent_details.first_name',
                        'last_name': '$talent_details.last_name',
                        'image_uri': '$talent_details.image_uri',
                        'email': '$user_details.email',
                    }
                },
            ]
        )
    elif entity_type == enums.Role.CLIENT:
        department_users_aggregation_query.extend(
            [
                {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'client_details'}},
                {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
                {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
                {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
                {
                    '$project': {
                        'user_id': '$client_details.user_id',
                        'first_name': '$client_details.first_name',
                        'last_name': '$client_details.last_name',
                        'image_uri': '$client_details.image_uri',
                        'email': '$user_details.email',
                    }
                },
            ]
        )
    return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, department_users_aggregation_query, page, page_size, paging_data=True)
