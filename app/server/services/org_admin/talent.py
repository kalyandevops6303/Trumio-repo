from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services import validations
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils
from app.server.utils.schema_util import ObjectId


class OrgAdminTalentService:

    def __init__(self, user_id: ObjectId):
        self.user_id = user_id

    async def get_all_talents_paginated(self) -> dict[str, Any]:
        """
        Get all the talents in the organization with their department and cohort information
        """
        existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': self.user_id})
        if not existing_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')

        existing_client = await validations.check_client_with_app_roles(self.user_id)
        is_org_admin = enums.OrganisationUserRole.CORPORATE_ADMIN.value in existing_client.get('app_roles', [])
        if not is_org_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_FORBIDDEN_ACCESS)

        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': self.user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client info not found')

        org_slug_id = client_info.get('org_slug_id')

        pipeline: list[dict[str, Any]] = [
            {'$match': {'assigned_to.entity_type': enums.Entity.TALENT.value, 'status': enums.OrganizationUnitStatus.ACTIVE.value, 'is_deleted': False, 'org_slug_id': org_slug_id}},
            {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
            {'$unwind': {'path': '$talent_details', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
            {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.COHORT,
                    'let': {'unit_id': '$org_unit.unit_id', 'unit_type': '$org_unit.unit_type'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$is_deleted', False]}, {'$eq': ['$_id', '$$unit_id']}, {'$eq': ['$$unit_type', enums.OrganizationUnitType.COHORT.value]}]}}}],
                    'as': 'cohort_details',
                }
            },
            {'$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.DEPARTMENT,
                    'let': {'unit_type': '$org_unit.unit_type', 'unit_id': '$org_unit.unit_id', 'cohort_dept_id': '$cohort_details.department_id'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$cond': {
                                        'if': {'$eq': ['$$unit_type', enums.OrganizationUnitType.DEPARTMENT.value]},
                                        'then': {'$eq': ['$_id', '$$unit_id']},
                                        'else': {'$eq': ['$_id', '$$cohort_dept_id']},
                                    }
                                }
                            }
                        }
                    ],
                    'as': 'department_details',
                }
            },
            {'$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_INVITATION,
                    'let': {'talent_id': '$assigned_to.entity_id', 'email': '$user_details.email'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$and': [
                                        {'$eq': ['$invitation_type', 'FLEXTERN_TALENT']},
                                        {'$or': [{'$eq': ['$is_deleted', False]}, {'$eq': ['$invitee.user_id', '$$talent_id']}, {'$eq': ['$invitee.user_id', '$$email']}]},
                                    ]
                                }
                            }
                        },
                        {'$sort': {'created_at': -1}},
                        {'$limit': 1},
                    ],
                    'as': 'invitation_details',
                }
            },
            {'$unwind': {'path': '$invitation_details', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_TEAM_INFO,
                    'let': {'talent_user_id': '$assigned_to.entity_id'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$in': ['$$talent_user_id', '$members.user_id']}, {'$eq': ['$is_deleted', False]}]}}}, {'$sort': {'created_at': -1}}, {'$limit': 1}],
                    'as': 'team_info_details',
                }
            },
            {'$unwind': {'path': '$team_info_details', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_PROJECTS,
                    'let': {'project_id_from_team_info': '$team_info_details.project_id'},
                    'pipeline': [{'$match': {'$expr': {'$eq': ['$_id', '$$project_id_from_team_info']}}}],
                    'as': 'project_details',
                }
            },
            {'$unwind': {'path': '$project_details', 'preserveNullAndEmptyArrays': True}},
            {
                '$addFields': {
                    'talent_status': {
                        '$switch': {
                            'branches': [
                                # User is Deavtivated
                                {'case': {'$ne': ['$user_details.account_status', enums.AccountStatus.ACTIVE.value]}, 'then': enums.TalentStatus.DEACTIVATED.value},
                                # Project Completed
                                {'case': {'$eq': ['$project_details.status', enums.ProjectLevel1Status.COMPLETED.value]}, 'then': enums.TalentStatus.PROJECT_COMPLETED.value},
                                # In Project
                                {
                                    'case': {
                                        '$and': [
                                            {'$lte': ['$project_details.listing_details.start_date_epoch', date_utils.get_current_timestamp()]},
                                            {'$gte': ['$project_details.listing_details.end_date_epoch', date_utils.get_current_timestamp()]},
                                        ]
                                    },
                                    'then': enums.TalentStatus.IN_PROJECT.value,
                                },
                                # Assigned to Project
                                {
                                    'case': {'$and': [{'$ne': ['$project_details', None]}, {'$ne': [{'$ifNull': ['$project_details._id', None]}, None]}]},
                                    'then': enums.TalentStatus.ASSIGNED_TO_PROJECT.value,
                                },
                                # Assigned to Cohort - check that cohort exists and has valid data
                                {
                                    'case': {'$and': [{'$ne': ['$cohort_details', None]}, {'$ne': [{'$ifNull': ['$cohort_details._id', None]}, None]}]},
                                    'then': enums.TalentStatus.ASSIGNED_TO_COHORT.value,
                                },
                                # Registered (check checkpoint status)
                                {
                                    'case': {'$in': ['$user_details.checkpoint', [enums.Checkpoint.COMPLETE.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.ACCOUNT_DETAILS.value]]},
                                    'then': enums.TalentStatus.REGISTERED.value,
                                },
                                # Invited
                                {
                                    'case': {
                                        '$and': [
                                            {'$ne': ['$invitation_details', None]},
                                            {'$lte': [{'$subtract': [date_utils.get_current_timestamp(), '$invitation_details.created_at']}, 7 * 24 * 60 * 60 * 1000]},  # 7 days in milliseconds
                                        ]
                                    },
                                    'then': enums.TalentStatus.INVITED.value,
                                },
                                # Invite Expired
                                {
                                    'case': {
                                        '$and': [
                                            {'$ne': ['$invitation_details', None]},
                                            {'$gt': [{'$subtract': [date_utils.get_current_timestamp(), '$invitation_details.created_at']}, 7 * 24 * 60 * 60 * 1000]},  # 7 days in milliseconds
                                        ]
                                    },
                                    'then': enums.TalentStatus.INVITE_EXPIRED.value,
                                },
                            ],
                            'default': 'No status found',
                        }
                    }
                }
            },
            {
                '$project': {
                    '_id': 0,
                    'talent_id': '$talent_details.user_id',
                    'first_name': '$talent_details.first_name',
                    'last_name': '$talent_details.last_name',
                    'email': '$user_details.email',
                    'image_uri': '$talent_details.image_uri',
                    'department_id': '$department_details._id',
                    'department_name': '$department_details.department_name',
                    'cohort_name': '$cohort_details.name',
                    'cohort_id': '$cohort_details._id',
                    'status': '$talent_status',
                    'joined_at': '$updated_at',
                }
            },
        ]

        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate=pipeline)
