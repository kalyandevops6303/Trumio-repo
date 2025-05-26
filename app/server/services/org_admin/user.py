from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.org_admin.organization_scope import AssignedEntity, CreateUserOrganizationScopeHistoryDB, OrganizationUnit
from app.server.models.org_admin.user import OrganisationUserFilter, OrganisationUserToggleStatusRequest, OrganisationUserUpdateRequest
from app.server.services import validations
from app.server.services.org_admin.organization_scope import create_user_org_assignments_bulk
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.utils import date_utils


class OrganisationUserService:
    def __init__(self, existing_entity: dict[str, Any], role: enums.Role):
        self.existing_entity = existing_entity
        self.role = role

    async def toggle_user_status(self, user_id: str, existing_user: dict[str, Any]):
        status_to_update = enums.AccountStatus.INACTIVE.value if existing_user['account_status'] == enums.AccountStatus.ACTIVE.value else enums.AccountStatus.ACTIVE.value

        await core_service.update_one(Collections.USERS, data_filter={'_id': user_id}, update={'$set': {'account_status': status_to_update}})

        return {'message': f'User status updated to {status_to_update.lower()} successfully'}

    async def toggle_user_org_unit_status(self, user_id: str, toggle_status_request: OrganisationUserToggleStatusRequest):
        existing_payload_user = await validations.check_user(user_id)
        await validations.check_user_id_belongs_to_org(user_id, self.existing_entity['org_slug_id'])

        is_corporate_admin = await validations.check_current_user_has_corporate_role(self.existing_entity['user_id'])

        if not is_corporate_admin and toggle_status_request.org_unit_type == enums.OrganizationUnitType.ORGANISATION.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='You are not authorized to perform this action')

        if toggle_status_request.org_unit_type == enums.OrganizationUnitType.ORGANISATION.value:
            return await self.toggle_user_status(user_id, existing_payload_user)

        if toggle_status_request.org_unit_id and toggle_status_request.org_unit_type:
            await validations.check_org_unit_exists(toggle_status_request.org_unit_id, toggle_status_request.org_unit_type)

        if not is_corporate_admin:
            if toggle_status_request.org_unit_type == enums.OrganizationUnitType.DEPARTMENT.value:
                if toggle_status_request.org_unit_type and toggle_status_request.org_unit_id:
                    await validations.check_user_org_unit(
                        self.existing_entity['user_id'], toggle_status_request.org_unit_id, toggle_status_request.org_unit_type, f'You are not assigned to this {toggle_status_request.org_unit_type}'
                    )

            # will cohorts have a department id
        user_org_unit = {}
        if toggle_status_request.org_unit_type and toggle_status_request.org_unit_id:
            user_org_unit = await validations.check_user_org_unit(user_id, toggle_status_request.org_unit_id, toggle_status_request.org_unit_type)
        status_to_update = enums.OrganizationUnitStatus.INACTIVE.value if user_org_unit['status'] == enums.OrganizationUnitStatus.ACTIVE.value else enums.OrganizationUnitStatus.ACTIVE.value
        await core_service.update_one(Collections.USER_ORGANIZATION_SCOPE, data_filter={'_id': user_org_unit['_id']}, update={'$set': {'status': status_to_update}})

        if user_org_unit['status'] != status_to_update:
            await core_service.create_one(
                Collections.USER_ORGANIZATION_SCOPE_HISTORY,
                CreateUserOrganizationScopeHistoryDB(
                    assigned_to=AssignedEntity(entity_id=user_id, entity_type=enums.Role[user_org_unit['assigned_to']['entity_type']]),
                    org_unit=OrganizationUnit(unit_type=toggle_status_request.org_unit_type, unit_id=toggle_status_request.org_unit_id),
                    assigned_by=AssignedEntity(entity_id=self.existing_entity['user_id'], entity_type=enums.Role.CLIENT),
                    status=enums.OrganizationUnitHistoryStatus.UNASSIGNED if status_to_update == enums.OrganizationUnitStatus.INACTIVE.value else enums.OrganizationUnitHistoryStatus.ASSIGNED,
                    org_slug_id=self.existing_entity['org_slug_id'],
                ).model_dump(),
            )
        return {'message': f'User {toggle_status_request.org_unit_type.lower()} status updated to {status_to_update.lower()} successfully'}

    async def get_department_and_project_advisory_users(self, page: int = 1, page_size: int = 10, department_id_filters: Optional[list[dict[str, Any]]] = None):
        aggregate_query: list[dict[str, Any]] = [
            {'$match': {'org_slug_id': self.existing_entity['org_slug_id'], 'invitation_type': {'$in': [enums.Role.DEPARTMENT_ADMIN, enums.Role.PROJECT_ADVISOR]}}},
            {'$lookup': {'from': Collections.USERS, 'localField': 'invitee.email', 'foreignField': 'email', 'as': 'user_details'}},
            {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'user_details._id', 'foreignField': 'user_id', 'as': 'client_info'}},
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$user_details._id'},
                    'pipeline': [
                        {
                            '$match': {'$expr': {'$eq': ['$$user_id', '$assigned_to.entity_id']}, 'org_unit.unit_type': 'department', 'status': enums.OrganizationUnitStatus.ACTIVE.value}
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
                                '_id': 0,
                                'department_id': '$department_details._id',
                                'department_name': '$department_details.department_name',
                                'department_identifier': '$department_details.department_identifier',
                            }
                        },
                    ],
                    'as': 'department_details',  # Rename the output array field
                }
            },
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$user_details._id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$eq': ['$$user_id', '$assigned_to.entity_id']}, 'org_unit.unit_type': 'cohort'}},  # Match user_id from the outer scope  # Filter by org_unit type
                        {
                            # Join with the DEPARTMENTS collection
                            '$lookup': {'from': Collections.COHORT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'cohort_details'}
                        },
                        {
                            # Unwind the department_details array (assuming one department per scope entry)
                            '$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}  # Keep scopes even if department lookup fails (optional)
                        },
                        {
                            # Project the department details from the joined collection
                            '$project': {'_id': 0, 'cohort_id': '$org_unit.unit_id', 'cohort_name': '$cohort_details.name'}  # Exclude the scope document ID  # Include the department name
                        },
                    ],
                    'as': 'cohort_details',  # Rename the output array field
                }
            },
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
        ]
        if department_id_filters:
            # Extract the list of department IDs to filter by
            department_ids_to_filter = [f['department_id'] for f in department_id_filters]
            # Add a $match stage to filter documents where at least one department_id
            # in the department_details array matches the provided filters.
            aggregate_query.append({'$match': {'department_details.department_id': {'$in': department_ids_to_filter}}})

        aggregate_query.extend(
            [
                {'$addFields': {'current_timestamp': date_utils.get_current_timestamp()}},
                {'$addFields': {'first_name': {'$ifNull': ['$client_info.first_name', '']}, 'last_name': {'$ifNull': ['$client_info.last_name', '']}}},
                {
                    '$project': {
                        '_id': '$user_details._id',
                        'date_added': '$created_at',
                        'name': {'$concat': ['$first_name', ' ', '$last_name']},
                        'first_name': '$client_info.first_name',
                        'last_name': '$client_info.last_name',
                        'email': '$user_details.email',
                        'department_details': {'$ifNull': ['$department_details', []]},
                        'cohort_details': {'$ifNull': ['$cohort_details', []]},
                        'user_level': {
                            '$cond': {
                                'if': {'$eq': ['$invitation_type', enums.Role.DEPARTMENT_ADMIN.value]},
                                'then': 'Department',
                                'else': {
                                    '$cond': {
                                        'if': {'$eq': ['$invitation_type', enums.Role.PROJECT_ADVISOR.value]},
                                        'then': 'Project',
                                        'else': '$invitation_type',  # Fallback to original value if neither matches (though the $match stage should prevent this)
                                    }
                                },
                            }
                        },
                        'role': '$invitation_type',
                        'image_uri': {'$ifNull': ['$client_info.image_uri', '']},
                        'status': {
                            '$cond': {
                                'if': {
                                    # Check if user_details exists and checkpoint indicates signup completion
                                    '$and': [
                                        {'$ifNull': ['$user_details', False]},  # Ensure user_details is not null
                                        {'$in': ['$user_details.checkpoint', [enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.COMPLETE.value]]},
                                    ]
                                },
                                'then': '$user_details.account_status',  # User signed up, use their account status
                                'else': {
                                    # User hasn't signed up, check invitation status based on expiry
                                    '$cond': {
                                        'if': {'$gt': ['$current_timestamp', '$invitee.token_expiry']},  # Compare current time with token expiry
                                        'then': 'expired',  # Invitation expired
                                        'else': 'invitation sent',  # Invitation still valid
                                    }
                                },
                            }
                        },
                        'user_checkpoint': '$user_details.checkpoint',
                    }
                },
            ]
        )

        return await core_service.query_read(Collections.FLEXTERN_INVITATION, aggregate_query, page, page_size, paging_data=True)

    async def get_corporate_admin_or_talent(self, role_type: str, page: int = 1, page_size: int = 10, department_id_filters: Optional[list[dict[str, Any]]] = None):
        aggregate_query: list[dict[str, Any]] = [
            {'$match': {'org_slug_id': self.existing_entity['org_slug_id'], 'invitation_type': role_type, 'invitee.email': {'$ne': ''}}},
            {'$lookup': {'from': Collections.USERS, 'localField': 'invitee.email', 'foreignField': 'email', 'as': 'user_details'}},
            {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': False}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'user_details._id', 'foreignField': 'user_id', 'as': 'client_info'}},
            {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'user_details._id', 'foreignField': 'user_id', 'as': 'talent_info'}},
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$user_details._id'},
                    'pipeline': [
                        {
                            '$match': {'$expr': {'$eq': ['$$user_id', '$assigned_to.entity_id']}, 'org_unit.unit_type': 'department', 'status': enums.OrganizationUnitStatus.ACTIVE.value}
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
                                '_id': 0,
                                'department_id': '$department_details._id',
                                'department_name': '$department_details.department_name',
                                'department_identifier': '$department_details.department_identifier',
                            }
                        },
                    ],
                    'as': 'department_details',  # Rename the output array field
                }
            },
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$user_details._id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$eq': ['$$user_id', '$assigned_to.entity_id']}, 'org_unit.unit_type': 'cohort'}},  # Match user_id from the outer scope  # Filter by org_unit type
                        {
                            # Join with the DEPARTMENTS collection
                            '$lookup': {'from': Collections.COHORT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'cohort_details'}
                        },
                        {
                            # Unwind the department_details array (assuming one department per scope entry)
                            '$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}  # Keep scopes even if department lookup fails (optional)
                        },
                        {
                            # Project the department details from the joined collection
                            '$project': {'_id': 0, 'cohort_id': '$org_unit.unit_id', 'cohort_name': '$cohort_details.name'}  # Exclude the scope document ID  # Include the department name
                        },
                    ],
                    'as': 'cohort_details',  # Rename the output array field
                }
            },
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
            {'$unwind': {'path': '$talent_info', 'preserveNullAndEmptyArrays': True}},
        ]
        if department_id_filters:
            # Extract the list of department IDs to filter by
            department_ids_to_filter = [f['department_id'] for f in department_id_filters]
            # Add a $match stage to filter documents where at least one department_id
            # in the department_details array matches the provided filters.
            aggregate_query.append({'$match': {'department_details.department_id': {'$in': department_ids_to_filter}}})
        aggregate_query.extend(
            [
                {'$addFields': {'current_timestamp': date_utils.get_current_timestamp()}},
                {
                    '$project': {
                        '_id': '$user_details._id',
                        'date_added': '$created_at',
                        'name': {
                            '$cond': {
                                'if': {'$eq': ['$user_details.user_type', enums.Role.CLIENT.value]},
                                'then': {'$concat': ['$client_info.first_name', ' ', '$client_info.last_name']},
                                'else': {
                                    '$cond': {
                                        'if': {'$eq': ['$user_details.user_type', enums.Role.TALENT.value]},
                                        'then': {'$concat': ['$talent_info.first_name', ' ', '$talent_info.last_name']},
                                        'else': '',  # Default to null if user_type is neither client nor talent
                                    }
                                },
                            }
                        },
                        'last_name': {
                            '$cond': {
                                'if': {'$eq': ['$user_details.user_type', enums.Role.CLIENT.value]},
                                'then': '$client_info.last_name',
                                'else': {'$cond': {'if': {'$eq': ['$user_details.user_type', enums.Role.TALENT.value]}, 'then': '$talent_info.last_name', 'else': None}},
                            }
                        },
                        'first_name': {
                            '$cond': {
                                'if': {'$eq': ['$user_details.user_type', enums.Role.CLIENT.value]},
                                'then': '$client_info.first_name',
                                'else': {'$cond': {'if': {'$eq': ['$user_details.user_type', enums.Role.TALENT.value]}, 'then': '$talent_info.first_name', 'else': None}},
                            }
                        },
                        'image_uri': {
                            '$cond': {
                                'if': {'$eq': ['$user_details.user_type', enums.Role.CLIENT.value]},
                                'then': '$client_info.image_uri',
                                'else': {
                                    '$cond': {
                                        'if': {'$eq': ['$user_details.user_type', enums.Role.TALENT.value]},
                                        'then': '$talent_info.image_uri',
                                        'else': '',  # Default to null if user_type is neither client nor talent
                                    }
                                },
                            }
                        },
                        'email': '$user_details.email',
                        'department_details': {'$ifNull': ['$department_details', []]},
                        'cohort_details': {'$ifNull': ['$cohort_details', []]},
                        'user_level': {
                            '$cond': {
                                'if': {'$eq': ['$invitation_type', enums.Role.DEPARTMENT_ADMIN.value]},
                                'then': 'Department',
                                'else': {
                                    '$cond': {
                                        'if': {'$eq': ['$invitation_type', enums.Role.PROJECT_ADVISOR.value]},
                                        'then': 'Project',
                                        'else': '$invitation_type',  # Fallback to original value if neither matches (though the $match stage should prevent this)
                                    }
                                },
                            }
                        },
                        'role': '$invitation_type',
                        'status': {
                            '$cond': {
                                'if': {
                                    # Check if user_details exists and checkpoint indicates signup completion
                                    '$and': [
                                        {'$ifNull': ['$user_details', False]},  # Ensure user_details is not null
                                        {'$in': ['$user_details.checkpoint', [enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.COMPLETE.value]]},
                                    ]
                                },
                                'then': '$user_details.account_status',  # User signed up, use their account status
                                'else': {
                                    # User hasn't signed up, check invitation status based on expiry
                                    '$cond': {
                                        'if': {'$gt': ['$current_timestamp', '$invitee.token_expiry']},  # Compare current time with token expiry
                                        'then': 'expired',  # Invitation expired
                                        'else': 'invitation sent',  # Invitation still valid
                                    }
                                },
                            }
                        },
                        'user_checkpoint': '$user_details.checkpoint',
                    }
                },
            ]
        )
        return await core_service.query_read(Collections.FLEXTERN_INVITATION, aggregate_query, page, page_size, paging_data=True)

    async def aggregate_user_details(self, user_id: str):
        aggregate_query: list[dict[str, Any]] = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': Collections.FLEXTERN_INVITATION, 'localField': 'email', 'foreignField': 'invitee.email', 'as': 'invitation_details'}},
            {'$unwind': {'path': '$invitation_details', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': '_id', 'foreignField': 'user_id', 'as': 'client_info'}},
            {'$lookup': {'from': Collections.TALENT_INFO, 'localField': '_id', 'foreignField': 'user_id', 'as': 'talent_info'}},
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$_id'},
                    'pipeline': [
                        {
                            '$match': {'$expr': {'$eq': ['$$user_id', '$assigned_to.entity_id']}, 'org_unit.unit_type': 'department', 'status': enums.OrganizationUnitStatus.ACTIVE.value}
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
                                '_id': 0,
                                'department_id': '$department_details._id',
                                'department_name': '$department_details.department_name',
                                'department_identifier': '$department_details.department_identifier',
                            }
                        },
                    ],
                    'as': 'department_details',  # Rename the output array field
                }
            },
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$_id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$eq': ['$$user_id', '$assigned_to.entity_id']}, 'org_unit.unit_type': 'cohort'}},  # Match user_id from the outer scope  # Filter by org_unit type
                        {
                            # Join with the DEPARTMENTS collection
                            '$lookup': {'from': Collections.COHORT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'cohort_details'}
                        },
                        {
                            # Unwind the department_details array (assuming one department per scope entry)
                            '$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}  # Keep scopes even if department lookup fails (optional)
                        },
                        {
                            # Project the department details from the joined collection
                            '$project': {'_id': 0, 'cohort_id': '$org_unit.unit_id', 'cohort_name': '$cohort_details.name'}  # Exclude the scope document ID  # Include the department name
                        },
                    ],
                    'as': 'cohort_details',  # Rename the output array field
                }
            },
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
            {'$unwind': {'path': '$talent_info', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'current_timestamp': date_utils.get_current_timestamp()}},
            {
                '$project': {
                    '_id': '$_id',
                    'date_added': '$created_at',
                    'name': {
                        '$cond': {
                            'if': {'$eq': ['$user_type', enums.Role.CLIENT.value]},
                            'then': {'$concat': ['$client_info.first_name', ' ', '$client_info.last_name']},
                            'else': {
                                '$cond': {
                                    'if': {'$eq': ['$user_details.user_type', enums.Role.TALENT.value]},
                                    'then': {'$concat': ['$talent_info.first_name', ' ', '$talent_info.last_name']},
                                    'else': None,  # Default to null if user_type is neither client nor talent
                                }
                            },
                        }
                    },
                    'first_name': {
                        '$cond': {
                            'if': {'$eq': ['$user_type', enums.Role.CLIENT.value]},
                            'then': '$client_info.first_name',
                            'else': {'$cond': {'if': {'$eq': ['$user_type', enums.Role.TALENT.value]}, 'then': '$talent_info.first_name', 'else': None}},
                        }
                    },
                    'last_name': {
                        '$cond': {
                            'if': {'$eq': ['$user_type', enums.Role.CLIENT.value]},
                            'then': '$client_info.last_name',
                            'else': {'$cond': {'if': {'$eq': ['$user_type', enums.Role.TALENT.value]}, 'then': '$talent_info.last_name', 'else': None}},
                        }
                    },
                    'email': '$email',
                    'department_details': '$department_details',
                    'cohort_details': '$cohort_details',
                    'user_level': {
                        '$cond': {
                            'if': {'$eq': ['$invitation_details.invitation_type', enums.Role.DEPARTMENT_ADMIN.value]},
                            'then': 'Department',
                            'else': {
                                '$cond': {
                                    'if': {'$eq': ['$invitation_details.invitation_type', enums.Role.PROJECT_ADVISOR.value]},
                                    'then': 'Project',
                                    'else': '$invitation_details.invitation_type',  # Fallback to original value if neither matches (though the $match stage should prevent this)
                                }
                            },
                        }
                    },
                    'role': '$invitation_details.invitation_type',
                    'status': {
                        '$cond': {
                            'if': {
                                # Check if user_details exists and checkpoint indicates signup completion
                                '$and': [{'$in': ['$checkpoint', [enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.COMPLETE.value]]}]
                            },
                            'then': '$account_status',  # User signed up, use their account status
                            'else': {
                                # User hasn't signed up, check invitation status based on expiry
                                '$cond': {
                                    'if': {'$gt': ['$current_timestamp', '$invitee.token_expiry']},  # Compare current time with token expiry
                                    'then': 'expired',  # Invitation expired
                                    'else': 'invitation sent',  # Invitation still valid
                                }
                            },
                        }
                    },
                    'user_checkpoint': '$user_details.checkpoint',
                }
            },
        ]
        user_info = await core_service.query_read(Collections.USERS, aggregate_query)
        return user_info[0]

    async def get_users_in_organisation(self, user_filter: OrganisationUserFilter, page: int = 1, page_size: int = 10):
        existing_user = await validations.check_user(self.existing_entity['user_id'])
        user_department_ids = await validations.find_user_department_ids(existing_user['_id'])
        await validations.check_organisation(self.existing_entity['org_slug_id'])

        corporate_admin_bool = await validations.check_corporate_admin_role_in_user(existing_user)

        if corporate_admin_bool:
            if user_filter.role_type == enums.OrganisationUserRole.CORPORATE_USER.value:
                return await self.get_department_and_project_advisory_users(page, page_size)

            return await self.get_corporate_admin_or_talent(user_filter.role_type, page, page_size)

        if user_filter.role_type == enums.OrganisationUserRole.CORPORATE_ADMIN.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have corporate admin role')
        if user_filter.role_type == enums.OrganisationUserRole.CORPORATE_USER.value:
            return await self.get_department_and_project_advisory_users(page, page_size, user_department_ids)

        return await self.get_corporate_admin_or_talent(user_filter.role_type, page, page_size, user_department_ids)

    async def get_user_details(self, user_id: str):
        existing_user = await validations.check_user(user_id)
        existing_client = await validations.check_client(existing_user['_id'])
        await validations.check_organisation(existing_client['org_slug_id'])

        corporate_admin_bool = await validations.check_corporate_admin_role_in_user(existing_user)

        fetched_user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})

        check_corporate_admin_bool_fetched_user = await validations.check_corporate_admin_role_in_user(fetched_user_details)

        if not corporate_admin_bool and check_corporate_admin_bool_fetched_user:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have corporate admin role')

        user_details = await self.aggregate_user_details(user_id)
        return user_details

    async def _update_user_personal_info(self, user_id: str, user_type: str, update_data: dict[str, Any]) -> None:
        """Update user's personal information in the appropriate collection."""
        if not (update_data.get('first_name') or update_data.get('last_name')):
            return

        collection = Collections.TALENT_INFO if user_type == enums.Role.TALENT.value else Collections.CLIENT_INFO
        await core_service.update_one(collection, data_filter={'user_id': user_id}, update={'$set': update_data})

    # pylint: disable=too-many-arguments
    # pylint: disable=too-many-positional-arguments
    async def _handle_existing_department_assignment(self, existing_assignment: dict[str, Any], user_id: str, user_type: str, department_id: str, session: Any) -> None:
        """Handle the case where a department assignment already exists."""
        if existing_assignment['org_unit']['status'] == enums.OrganizationUnitStatus.ACTIVE.value:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User already assigned to this department')

        if existing_assignment['org_unit']['status'] == enums.OrganizationUnitStatus.INACTIVE.value:
            list_of_history_creations = []
            await core_service.update_one(
                Collections.USER_ORGANIZATION_SCOPE, data_filter={'_id': existing_assignment['_id']}, update={'$set': {'status': enums.OrganizationUnitStatus.ACTIVE.value}}, session=session
            )

            list_of_history_creations.append(
                CreateUserOrganizationScopeHistoryDB(
                    assigned_to=AssignedEntity(entity_id=user_id, entity_type=user_type),
                    org_unit=OrganizationUnit(unit_type='department', unit_id=department_id),
                    assigned_by=AssignedEntity(entity_id=self.existing_entity['user_id'], entity_type=self.role),
                    org_slug_id=self.existing_entity['org_slug_id'],
                    status=enums.OrganizationUnitHistoryStatus.ASSIGNED,
                ).model_dump()
            )

            existing_active_assignments = await core_service.query_read_all(
                Collections.USER_ORGANIZATION_SCOPE,
                aggregate=[
                    {
                        '$match': {
                            'assigned_to.entity_id': user_id,
                            'org_unit.unit_id': {'$ne': department_id},
                            'org_unit.unit_type': 'department',
                            'is_deleted': False,
                            'status': enums.OrganizationUnitStatus.ACTIVE.value,
                        }
                    }
                ],
            )

            # Deactivate existing assignments and create history entries
            for assignment in existing_active_assignments:
                deactivation_history = CreateUserOrganizationScopeHistoryDB(
                    assigned_to=AssignedEntity(entity_id=user_id, entity_type=user_type),
                    org_unit=OrganizationUnit(unit_type='department', unit_id=assignment['org_unit']['unit_id']),
                    assigned_by=AssignedEntity(entity_id=self.existing_entity['user_id'], entity_type=self.role),
                    org_slug_id=self.existing_entity['org_slug_id'],
                    status=enums.OrganizationUnitHistoryStatus.UNASSIGNED,
                )
                list_of_history_creations.append(deactivation_history.model_dump())

            await core_service.create_many(Collections.USER_ORGANIZATION_SCOPE_HISTORY, data=list_of_history_creations, session=session)

            await core_service.update_many(
                Collections.USER_ORGANIZATION_SCOPE,
                data_filter={
                    'assigned_to.entity_id': user_id,
                    'org_unit.unit_type': 'department',
                    'org_unit.unit_id': {'$ne': department_id},
                    'is_deleted': False,
                    'status': enums.OrganizationUnitStatus.ACTIVE.value,
                },
                update={'$set': {'status': enums.OrganizationUnitStatus.INACTIVE.value}},
                session=session,
            )

    async def _create_new_department_assignment(self, user_id: str, user_type: str, department_id: str, session: Any) -> None:
        """Create a new department assignment and handle history."""
        list_of_history_creations = []
        new_assignment: dict[tuple[str, str], dict[str, Any]] = {}
        # Create new assignment

        new_assignment[(user_type, user_id)] = {
            'assigned_to': AssignedEntity(entity_id=user_id, entity_type=user_type),
            'org_units': [OrganizationUnit(unit_type='department', unit_id=department_id)],
            'assigned_by': AssignedEntity(entity_id=self.existing_entity['user_id'], entity_type=self.role),
            'org_slug_id': self.existing_entity['org_slug_id'],
        }

        # Add assignment history
        assignment_history = CreateUserOrganizationScopeHistoryDB(
            assigned_to=AssignedEntity(entity_id=user_id, entity_type=user_type),
            org_unit=OrganizationUnit(unit_type='department', unit_id=department_id),
            assigned_by=AssignedEntity(entity_id=self.existing_entity['user_id'], entity_type=self.role),
            org_slug_id=self.existing_entity['org_slug_id'],
            status=enums.OrganizationUnitHistoryStatus.ASSIGNED,
        )
        list_of_history_creations.append(assignment_history.model_dump())

        # Handle existing active assignments
        existing_active_assignments = await core_service.query_read_all(
            Collections.USER_ORGANIZATION_SCOPE,
            aggregate=[{'$match': {'assigned_to.entity_id': user_id, 'org_unit.unit_type': 'department', 'is_deleted': False, 'status': enums.OrganizationUnitStatus.ACTIVE.value}}],
        )

        # Deactivate existing assignments and create history entries
        for assignment in existing_active_assignments:
            deactivation_history = CreateUserOrganizationScopeHistoryDB(
                assigned_to=AssignedEntity(entity_id=user_id, entity_type=user_type),
                org_unit=OrganizationUnit(unit_type='department', unit_id=assignment['org_unit']['unit_id']),
                assigned_by=AssignedEntity(entity_id=self.existing_entity['user_id'], entity_type=self.role),
                org_slug_id=self.existing_entity['org_slug_id'],
                status=enums.OrganizationUnitHistoryStatus.UNASSIGNED,
            )
            list_of_history_creations.append(deactivation_history.model_dump())

        # Update existing assignments to inactive
        await core_service.update_many(
            Collections.USER_ORGANIZATION_SCOPE,
            data_filter={'assigned_to.entity_id': user_id, 'org_unit.unit_type': 'department', 'is_deleted': False, 'status': enums.OrganizationUnitStatus.ACTIVE.value},
            update={'$set': {'status': enums.OrganizationUnitStatus.INACTIVE.value}},
            session=session,
        )

        # Create new assignment
        await create_user_org_assignments_bulk(new_assignment, session=session)

        # Create all history entries
        await core_service.create_many(Collections.USER_ORGANIZATION_SCOPE_HISTORY, data=list_of_history_creations, session=session)

    async def update_user_details(self, user_id: str, user_details: OrganisationUserUpdateRequest):
        """Update user details including personal information and department assignments."""
        # Validate user exists and get their details
        existing_user = await validations.check_user(user_id)
        user_type = existing_user['user_type']

        # Validate user type specific profile
        if user_type == enums.Role.TALENT.value:
            await validations.check_talent(user_id)
        else:
            await validations.check_client(user_id)

        # Validate organization context
        await validations.check_organisation(self.existing_entity['org_slug_id'])

        # Handle department assignment if provided
        department_id = user_details.department_id
        if department_id:
            await validations.check_department(department_id)
            user_details.department_id = None  # Remove from update data

        # Update personal information
        user_update_data = user_details.model_dump(exclude_none=True)
        await self._update_user_personal_info(user_id, user_type, user_update_data)

        # Handle department assignment if provided
        if department_id:
            existing_assignment = await core_service.read_one(
                Collections.USER_ORGANIZATION_SCOPE, data_filter={'assigned_to.entity_id': user_id, 'org_unit.unit_id': department_id, 'org_unit.unit_type': 'department', 'is_deleted': False}
            )

            async with await core_service.get_session() as session:
                async with session.start_transaction():
                    if existing_assignment:
                        await self._handle_existing_department_assignment(existing_assignment, user_id, user_type, department_id, session)
                    else:
                        await self._create_new_department_assignment(user_id, user_type, department_id, session)

        return {'message': 'User details updated successfully'}
