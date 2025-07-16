# pylint: disable=too-many-lines
from datetime import timedelta
from typing import Any, Optional

from app.server.static import enums
from app.server.static.collections import Collections


def get_department_scope_aggregation_query(user_id: str):
    return [
        {
            '$lookup': {
                'from': Collections.USER_ORGANIZATION_SCOPE,
                'let': {'department_id': '$department_id'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$and': [
                                    {'$eq': ['$assigned_to.entity_id', user_id]},
                                    {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.DEPARTMENT]},
                                    {'$eq': ['$is_deleted', False]},
                                    {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE]},
                                    {'$eq': ['$org_unit.unit_id', '$$department_id']},
                                ]
                            }
                        }
                    },
                    {'$project': {'department_id': '$org_unit.unit_id', '_id': 0}},
                ],
                'as': 'department_scope',
            }
        },
        {'$match': {'$expr': {'$gt': [{'$size': {'$ifNull': ['$department_scope', []]}}, 0]}}},
    ]


def get_cohort_list_aggregation_query(current_date_timestamp: int, cohort_status_list: list[enums.CohortStatus]):
    return [
        {'$match': {'is_deleted': False}},
        {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'department_id', 'foreignField': '_id', 'as': 'department_details'}},
        {'$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.SKILLS,
                'let': {'skill_ids': '$skills'},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$skill_ids']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'skill_details',
            }
        },
        {
            '$lookup': {
                'from': Collections.USER_ORGANIZATION_SCOPE,
                'let': {'cohort_id': '$_id'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$and': [
                                    {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.COHORT]},
                                    {'$eq': ['$org_unit.unit_id', '$$cohort_id']},
                                    {'$eq': ['$assigned_to.entity_type', enums.Role.TALENT]},
                                    {'$eq': ['$is_deleted', False]},
                                ]
                            }
                        }
                    },
                    {
                        '$facet': {
                            'active': [{'$match': {'$expr': {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE]}}}, {'$project': {'user_id': '$assigned_to.entity_id', '_id': 0}}],
                            'total': [{'$project': {'user_id': '$assigned_to.entity_id', '_id': 0}}],
                            'universities_count': [
                                {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
                                {'$group': {'_id': '$talent_details.educational_institute.institution', 'count': {'$sum': 1}}},
                            ],
                        }
                    },
                    {'$project': {'active_talents': '$active', 'total_talents': '$total', 'universities_count': '$universities_count'}},
                ],
                'as': 'talents_stats',
            }
        },
        {'$unwind': {'path': '$talents_stats', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_PROJECTS,
                'let': {'cohort_id': '$_id'},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$cohort_id', '$$cohort_id']}, {'$eq': ['$is_deleted', False]}]}}},
                    {
                        '$facet': {
                            'active': [
                                {'$match': {'$expr': {'$and': [{'$eq': ['$is_eligible_for_start', True]}, {'$eq': ['$status', enums.ProjectLevel1Status.OPEN]}]}}},
                                {'$project': {'name': 1, '_id': 0}},
                            ],
                            'total': [{'$match': {'$expr': {'$and': [{'$eq': ['$status', enums.ProjectLevel1Status.OPEN]}]}}}, {'$project': {'_id': 1}}],
                            'roles': [{'$match': {'$expr': {'$and': [{'$eq': ['$status', enums.ProjectLevel1Status.OPEN]}]}}}, {'$project': {'roles': 1, '_id': 0}}, {'$unwind': '$roles'}],
                        }
                    },
                    {'$project': {'active_projects': '$active', 'total_projects': '$total', 'roles': '$roles'}},
                ],
                'as': 'projects_stats',
            }
        },
        {'$unwind': {'path': '$projects_stats', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'created_by.entity_id', 'foreignField': 'user_id', 'as': 'created_by_client_details'}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'created_by.entity_id', 'foreignField': '_id', 'as': 'created_by_user_details'}},
        {'$unwind': {'path': '$created_by_client_details', 'preserveNullAndEmptyArrays': True}},
        {'$unwind': {'path': '$created_by_user_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.APP_ROLES,
                'let': {'app_roles': {'$ifNull': ['$created_by_user_details.app_roles', []]}},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$app_roles']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'created_by_user_details.role_details',
            }
        },
        {
            '$addFields': {
                'status': {
                    '$cond': {
                        'if': {'$and': [{'$lte': ['$end_date', current_date_timestamp]}, {'$eq': ['$status', enums.CohortStatus.ACTIVE]}]},
                        'then': enums.CohortStatus.COMPLETED,
                        'else': '$status',
                    }
                },
                'total_universities': {'$ifNull': ['$talents_stats.universities_count', []]},
            }
        },
        {'$match': {'$expr': {'$in': ['$status', cohort_status_list]}}},
        {'$lookup': {'from': Collections.FLEXTERN_TEAM_INFO, 'localField': '_id', 'foreignField': 'cohort_id', 'as': 'team_details'}},
        {'$sort': {'created_at': -1}},
        {
            '$project': {
                'cohort_name': '$name',
                'created_at': '$created_at',
                'department': {'name': '$department_details.department_name', '_id': '$department_details._id'},
                'key_skills': '$skill_details.name',
                'active_talent_count': {'$size': {'$ifNull': ['$talents_stats.active_talents', []]}},
                'total_talent_count': {'$size': {'$ifNull': ['$talents_stats.total_talents', []]}},
                'total_university_count': {'$size': {'$ifNull': ['$total_universities', []]}},
                'active_project_count': {'$size': {'$ifNull': ['$projects_stats.active_projects', []]}},
                'total_project_count': {'$size': {'$ifNull': ['$projects_stats.total_projects', []]}},
                'total_team_count': {'$size': {'$ifNull': ['$team_details', []]}},
                'total_roles_count': {'$size': {'$ifNull': ['$projects_stats.roles', []]}},
                'created_by': {
                    'first_name': '$created_by_client_details.first_name',
                    'last_name': '$created_by_client_details.last_name',
                    'email': '$created_by_user_details.email',
                    'image_uri': '$created_by_client_details.image_uri',
                    'role': {'$arrayElemAt': ['$created_by_user_details.role_details.name', 0]},
                },
                'status': '$status',
                'start_date': '$start_date',
                'end_date': '$end_date',
                'date_duration': {'$dateDiff': {'startDate': {'$toDate': '$start_date'}, 'endDate': {'$toDate': '$end_date'}, 'unit': 'week'}},
            }
        },
    ]


def get_cohort_talents_aggregation_query(cohort_id: str, current_timestamp: int):
    return [
        {'$match': {'org_unit.unit_type': enums.OrganizationUnitType.COHORT, 'org_unit.unit_id': cohort_id, 'assigned_to.entity_type': enums.Entities.TALENT}},
        {'$lookup': {'from': Collections.COHORT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'cohort_info'}},
        {'$unwind': {'path': '$cohort_info', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'cohort_info.department_id', 'foreignField': '_id', 'as': 'department_details'}},
        {'$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
        {'$unwind': {'path': '$talent_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'talent_details.role', 'foreignField': '_id', 'as': 'talent_role'}},
        {'$unwind': {'path': '$talent_role', 'preserveNullAndEmptyArrays': True}},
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
                                    {'$eq': ['$is_deleted', False]},
                                    {'$or': [{'$eq': ['$invitee.user_id', '$$talent_id']}, {'$eq': ['$invitee.user_id', '$$email']}]},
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
                'let': {'user_id': '$assigned_to.entity_id', 'cohort_id': cohort_id},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$in': ['$$user_id', '$members.user_id']}, {'$eq': ['$cohort_id', '$$cohort_id']}]}}},
                    {'$unwind': '$members'},
                    {'$match': {'$expr': {'$eq': ['$members.user_id', '$$user_id']}}},
                ],
                'as': 'team_info_details',
            }
        },
        {'$addFields': {'team_info_details': {'$arrayElemAt': [{'$ifNull': ['$team_info_details', []]}, 0]}}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_PROJECTS,
                'let': {'project_id_from_team_info': '$team_info_details.project_id'},
                'pipeline': [{'$match': {'$expr': {'$eq': ['$_id', '$$project_id_from_team_info']}}}],
                'as': 'project_details',
            }
        },
        {'$unwind': {'path': '$project_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.FLEXTERN_MILESTONES, 'localField': 'team_info_details.project_id', 'foreignField': 'project_id', 'as': 'milestones'}},
        {'$addFields': {'milestones': {'$sortArray': {'input': '$milestones', 'sortBy': {'seq': 1}}}}},
        {
            '$addFields': {
                'last_in_progress_milestone': {
                    '$reduce': {
                        'input': '$milestones',
                        'initialValue': None,
                        'in': {
                            '$cond': [
                                {'$eq': ['$$this.status', enums.MilestoneStatus.IN_PROGRESS]},
                                '$$this',
                                {
                                    '$cond': [
                                        {'$eq': ['$$this.status', enums.MilestoneStatus.IN_REVIEW]},
                                        '$$this',
                                        {'$cond': [{'$eq': ['$$this.status', enums.MilestoneStatus.COMPLETED]}, '$$this', '$$value']},
                                    ]
                                },
                            ]
                        },
                    }
                }
            }
        },
        {
            '$addFields': {
                'talent_status': {
                    '$switch': {
                        'branches': [
                            {
                                'case': {'$in': ['$user_details.account_status', [enums.AccountStatus.BLOCKED.value, enums.AccountStatus.INACTIVE.value, enums.AccountStatus.RESTRICTED.value]]},
                                'then': enums.TalentStatus.REMOVED.value,
                            },
                            {
                                'case': {
                                    '$and': [{'$eq': ['$project_details.status', enums.ProjectLevel1Status.COMPLETED.value]}, {'$eq': ['$user_details.checkpoint', enums.Checkpoint.COMPLETE.value]}]
                                },
                                'then': enums.TalentStatus.PROJECT_COMPLETED.value,
                            },
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': [{'$ifNull': ['$project_details._id', None]}, None]},
                                        {'$lte': ['$project_details.details.expected_start_date', current_timestamp]},
                                        {'$eq': ['$user_details.checkpoint', enums.Checkpoint.COMPLETE.value]},
                                    ]
                                },
                                'then': enums.TalentStatus.ONGOING_PROJECT.value,
                            },
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$project_details', None]},
                                        {'$ne': [{'$ifNull': ['$project_details._id', None]}, None]},
                                        {'$eq': ['$user_details.checkpoint', enums.Checkpoint.COMPLETE.value]},
                                    ]
                                },
                                'then': enums.TalentStatus.ASSIGNED_TO_PROJECT.value,
                            },
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$cohort_info', None]},
                                        {'$ne': [{'$ifNull': ['$cohort_info._id', None]}, None]},
                                        {'$in': ['$user_details.checkpoint', [enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.COMPLETE.value]]},
                                    ]
                                },
                                'then': enums.TalentStatus.ASSIGNED_TO_COHORT.value,
                            },
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$department_details', None]},
                                        {'$ne': [{'$ifNull': ['$department_details._id', None]}, None]},
                                        {'$in': ['$user_details.checkpoint', [enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.COMPLETE.value]]},
                                    ]
                                },
                                'then': enums.TalentStatus.ASSIGNED_TO_DEPARTMENT.value,
                            },
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$invitation_details', None]},
                                        {'$lte': [{'$subtract': [current_timestamp, '$invitation_details.created_at']}, int(timedelta(days=7).total_seconds() * 1000)]},
                                    ]
                                },
                                'then': enums.TalentStatus.INVITED.value,
                            },
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$invitation_details', None]},
                                        {'$gt': [{'$subtract': [current_timestamp, '$invitation_details.created_at']}, int(timedelta(days=7).total_seconds() * 1000)]},
                                    ]
                                },
                                'then': enums.TalentStatus.INVITE_EXPIRED.value,
                            },
                        ],
                        'default': enums.TalentStatus.UNASSIGNED.value,
                    }
                }
            }
        },
        {'$sort': {'invitation_details.updated_at': -1}},
        {
            '$project': {
                '_id': '$user_details._id',
                'first_name': '$talent_details.first_name',
                'last_name': '$talent_details.last_name',
                'email': '$user_details.email',
                'image_uri': '$talent_details.image_uri',
                'role': '$talent_role.name',
                'cohort_status': '$talent_status',
                'user_status': '$status',
                'project_name': '$project_details.details.name',
                'last_in_progress_milestone': '$last_in_progress_milestone.name',
                'start_date': '$cohort_info.start_date',
                'end_date': '$cohort_info.end_date',
            }
        },
    ]


def get_cohort_clients_aggregation_query(cohort_id: str, current_date_timestamp: int):
    return [
        {'$match': {'org_unit.unit_type': enums.OrganizationUnitType.COHORT, 'org_unit.unit_id': cohort_id, 'assigned_to.entity_type': enums.Entities.CLIENT}},
        {'$lookup': {'from': Collections.COHORT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'cohort_info'}},
        {'$unwind': {'path': '$cohort_info', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'client_details'}},
        {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.APP_ROLES,
                'let': {'app_roles': {'$ifNull': ['$user_details.app_roles', []]}},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$app_roles']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'role_details',
            }
        },
        {
            '$lookup': {
                'from': Collections.FLEXTERN_INVITATION,
                'let': {'user_email': '$user_details.email'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {'$and': [{'$eq': ['$invitee.email', '$$user_email']}, {'$eq': ['$is_deleted', False]}, {'$eq': ['$invitation_type', enums.InvitationType.PROJECT_ADVISOR.value]}]}
                        }
                    }
                ],
                'as': 'invitation_details',
            }
        },
        {'$unwind': {'path': '$invitation_details', 'preserveNullAndEmptyArrays': False}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_PROJECTS,
                'let': {'cohort_id': '$cohort_info._id'},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$cohort_id', '$$cohort_id']}, {'$eq': ['$is_deleted', False]}]}}},
                    {
                        '$addFields': {
                            'status': {
                                '$cond': {
                                    'if': {
                                        '$and': [
                                            {'$eq': ['$is_eligible_for_start', True]},
                                            {'$lt': [current_date_timestamp, '$details.expected_start_date']},
                                            {'$eq': ['$status', enums.ProjectLevel1Status.OPEN.value]},
                                        ]
                                    },
                                    'then': enums.ProjectLevel1Status.ACTIVE.value,
                                    'else': {
                                        '$cond': {
                                            'if': {
                                                '$and': [
                                                    {'$eq': ['$is_eligible_for_start', True]},
                                                    {'$gte': [current_date_timestamp, '$details.expected_start_date']},
                                                    {'$eq': ['$status', enums.ProjectLevel1Status.OPEN.value]},
                                                ]
                                            },
                                            'then': enums.ProjectLevel1Status.ON_GOING.value,
                                            'else': '$status',
                                        }
                                    },
                                }
                            }
                        }
                    },
                    {'$match': {'$expr': {'$eq': ['$status', enums.ProjectLevel1Status.ACTIVE.value]}}},
                    {'$project': {'name': 1, '_id': 0}},
                ],
                'as': 'projects',
            }
        },
        {'$sort': {'invitation_details.updated_at': -1}},
        {
            '$project': {
                '_id': '$user_details._id',
                'first_name': '$client_details.first_name',
                'last_name': '$client_details.last_name',
                'email': '$user_details.email',
                'image_uri': '$client_details.image_uri',
                'role': {'$arrayElemAt': ['$role_details.name', 0]},
                'date_added': '$created_at',
                'status': {
                    '$cond': {
                        'if': {
                            # Check if user_details exists and checkpoint indicates signup completion
                            '$and': [{'$in': ['$user_details.checkpoint', [enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.COMPLETE.value]]}]
                        },
                        'then': '$user_details.account_status',  # User signed up, use their account status
                        'else': {
                            # User hasn't signed up, check invitation status based on expiry
                            '$cond': {
                                'if': {'$gt': [current_date_timestamp, '$invitation_details.invitee.token_expiry']},  # Compare current time with token expiry
                                'then': enums.UserListStatus.EXPIRED.value,  # Invitation expired
                                'else': enums.UserListStatus.INVITATION_SENT.value,  # Invitation still valid
                            }
                        },
                    }
                },
                'org_unit_status': '$status',
                'active_project_count': {'$size': {'$ifNull': ['$projects', []]}},
            }
        },
    ]


def get_cohort_projects_aggregation_query(cohort_id: str, current_date_timestamp: int):
    return [
        {'$match': {'cohort_id': cohort_id}},
        {
            '$addFields': {
                'status': {
                    '$cond': {
                        'if': {
                            '$and': [
                                {'$eq': ['$is_eligible_for_start', True]},
                                {'$lt': [current_date_timestamp, '$details.expected_start_date']},
                                {'$eq': ['$status', enums.ProjectLevel1Status.OPEN.value]},
                            ]
                        },
                        'then': enums.ProjectLevel1Status.ACTIVE.value,
                        'else': {
                            '$cond': {
                                'if': {
                                    '$and': [
                                        {'$eq': ['$is_eligible_for_start', True]},
                                        {'$gte': [current_date_timestamp, '$details.expected_start_date']},
                                        {'$eq': ['$status', enums.ProjectLevel1Status.OPEN.value]},
                                    ]
                                },
                                'then': enums.ProjectLevel1Status.ON_GOING.value,
                                'else': '$status',
                            }
                        },
                    }
                }
            }
        },
        {
            '$project': {
                '_id': 1,
                'name': '$details.name',
                'status': 1,
                'start_date': '$details.expected_start_date',
                'end_date': {'$add': ['$details.expected_start_date', {'$multiply': ['$details.expected_duration.duration', 7 * 24 * 60 * 60 * 1000]}]},  # weeks to ms
            }
        },
    ]


def get_department_history_aggregation_query(user_id: str, department_id: Optional[str] = None) -> list[dict[str, Any]]:
    department_history_pipeline: list[dict[str, Any]] = []
    if department_id:
        department_history_pipeline.append({'$match': {'org_unit.unit_id': department_id, 'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT.value, 'assigned_to.entity_id': user_id}})
    else:
        department_history_pipeline.append({'$match': {'assigned_to.entity_id': user_id, 'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT.value}})

    department_history_pipeline.extend(
        [
            {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'department_info'}},
            {'$unwind': {'path': '$department_info', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_info'}},
            {'$unwind': {'path': '$user_info', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'client_info'}},
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_by.entity_id', 'foreignField': '_id', 'as': 'action_performed_by_user_info'}},
            {'$unwind': {'path': '$action_performed_by_user_info', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_by.entity_id', 'foreignField': 'user_id', 'as': 'action_performed_by_client_info'}},
            {'$unwind': {'path': '$action_performed_by_client_info', 'preserveNullAndEmptyArrays': True}},
            {'$sort': {'created_at': -1}},
            {
                '$project': {
                    '_id': 1,
                    'department_name': '$department_info.department_name',
                    'department_identifier': '$department_info.department_identifier',
                    'status': '$status',
                    'action_performed_at': '$created_at',
                    'action_performed_by': {
                        'email': '$action_performed_by_user_info.email',
                        'first_name': {'$ifNull': ['$action_performed_by_client_info.first_name', enums.Entities.SYSTEM.value]},
                        'last_name': {'$ifNull': ['$action_performed_by_client_info.last_name', '']},
                        'image_uri': {'$ifNull': ['$action_performed_by_client_info.image_uri', '']},
                    },
                    'action_performed_on': {'email': '$user_info.email', 'first_name': '$client_info.first_name', 'last_name': '$client_info.last_name', 'image_uri': '$client_info.image_uri'},
                }
            },
        ]
    )
    return department_history_pipeline


def get_department_talents_aggregation_query(department_id: str, current_timestamp: int):
    return [
        {
            '$lookup': {
                'let': {'department_id': department_id},
                'from': Collections.COHORT,
                'pipeline': [{'$match': {'$expr': {'$eq': ['$department_id', '$$department_id']}}}],
                'as': 'department_cohorts',
            }
        },
        {
            '$match': {
                'org_unit.unit_type': {'$in': ['department', 'cohort']},
                '$or': [{'org_unit.unit_id': department_id}, {'$expr': {'$in': ['$org_unit.unit_id', {'$map': {'input': '$department_cohorts', 'as': 'cohort', 'in': '$$cohort._id'}}]}}],
                'assigned_to.entity_type': enums.Entities.TALENT.value,
            }
        },
        {
            '$lookup': {
                'from': Collections.USER_ORGANIZATION_SCOPE,
                'let': {'user_id': '$assigned_to.entity_id'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$and': [
                                    {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.COHORT]},
                                    {'$eq': ['$assigned_to.entity_id', '$$user_id']},
                                    {'$eq': ['$is_deleted', False]},
                                    {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE]},
                                ]
                            }
                        }
                    },
                    {'$project': {'cohort_id': '$org_unit.unit_id', '_id': 0}},
                    {'$lookup': {'from': Collections.COHORT, 'localField': 'cohort_id', 'foreignField': '_id', 'as': 'cohort_details'}},
                    {'$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}},
                    {
                        '$project': {
                            'cohort_id': '$cohort_details._id',
                            'cohort_name': '$cohort_details.name',
                            'cohort_status': '$cohort_details.status',
                            'cohort_start_date': '$cohort_details.start_date',
                            'cohort_end_date': '$cohort_details.end_date',
                        }
                    },
                ],
                'as': 'cohort_details',
            }
        },
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
        {'$unwind': {'path': '$talent_details', 'preserveNullAndEmptyArrays': True}},
        {'$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'talent_details.role', 'foreignField': '_id', 'as': 'talent_role'}},
        {'$unwind': {'path': '$talent_role', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'first_name': {'$ifNull': ['$talent_details.first_name', '']}, 'last_name': {'$ifNull': ['$talent_details.last_name', '']}}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_INVITATION,
                'let': {'user_email': '$user_details.email'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {'$and': [{'$eq': ['$invitee.email', '$$user_email']}, {'$eq': ['$is_deleted', False]}, {'$eq': ['$invitation_type', enums.InvitationType.FLEXTERN_TALENT.value]}]}
                        }
                    }
                ],
                'as': 'invitation_details',
            }
        },
        {'$unwind': {'path': '$invitation_details', 'preserveNullAndEmptyArrays': False}},
        {'$sort': {'invitation_details.updated_at': -1}},
        {
            '$group': {
                '_id': '$user_details._id',
                'name': {'$first': {'$concat': [{'$ifNull': ['$talent_details.first_name', '']}, ' ', {'$ifNull': ['$talent_details.last_name', '']}]}},
                'email': {'$first': '$user_details.email'},
                'image_uri': {'$first': {'$ifNull': ['$talent_details.image_uri', '']}},
                'role': {'$first': '$invitation_details.invitation_type'},
                'cohort_details': {'$addToSet': '$cohort_details'},
                'date_added': {'$first': '$invitation_details.created_at'},
                'status': {
                    '$first': {
                        '$cond': {
                            'if': {
                                # Check if user_details exists and checkpoint indicates signup completion
                                '$and': [{'$in': ['$user_details.checkpoint', [enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.COMPLETE.value]]}]
                            },
                            'then': '$user_details.account_status',  # User signed up, use their account status
                            'else': {
                                # User hasn't signed up, check invitation status based on expiry
                                '$cond': {
                                    'if': {'$gt': [current_timestamp, '$invitation_details.invitee.token_expiry']},  # Compare current time with token expiry
                                    'then': enums.UserListStatus.EXPIRED.value,  # Invitation expired
                                    'else': enums.UserListStatus.INVITATION_SENT.value,  # Invitation still valid
                                }
                            },
                        }
                    }
                },
                'org_unit_status': {'$first': '$status'},
                'first_name': {'$first': {'$ifNull': ['$talent_details.first_name', '']}},
                'last_name': {'$first': {'$ifNull': ['$talent_details.last_name', '']}},
            }
        },
    ]


def get_department_project_advisory_aggregation_query(current_timestamp: int, department_id: str):
    return [
        {
            '$match': {
                '$or': [
                    # Match department org units
                    {'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT, 'org_unit.unit_id': department_id, 'assigned_to.entity_type': enums.Entities.CLIENT},
                    # Match cohort org units that belong to the department
                    {'org_unit.unit_type': enums.OrganizationUnitType.COHORT, 'org_unit.unit_id': {'$exists': True}, 'assigned_to.entity_type': enums.Entities.CLIENT},
                ]
            }
        },
        # Add lookup to get cohort details to filter by department_id
        {
            '$lookup': {
                'from': Collections.COHORT,
                'let': {'cohort_id': '$org_unit.unit_id'},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$_id', '$$cohort_id']}, {'$eq': ['$department_id', department_id]}]}}},
                    {'$project': {'cohort_name': '$name', 'cohort_status': '$status', 'cohort_start_date': '$start_date', 'cohort_end_date': '$end_date', 'cohort_id': '$_id', '_id': 0}},
                ],
                'as': 'cohort_info',
            }
        },
        # Only keep records that either:
        # 1. Are department org units (cohort_info will be empty)
        # 2. Are cohort org units that belong to the department (cohort_info will have a match)
        {'$match': {'$or': [{'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT}, {'$expr': {'$gt': [{'$size': '$cohort_info'}, 0]}}]}},
        {'$unwind': {'path': '$cohort_info', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_INVITATION,
                'let': {'user_email': '$user_details.email'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {'$and': [{'$eq': ['$invitee.email', '$$user_email']}, {'$eq': ['$is_deleted', False]}, {'$eq': ['$invitation_type', enums.InvitationType.PROJECT_ADVISOR.value]}]}
                        }
                    }
                ],
                'as': 'invitation_details',
            }
        },
        {'$unwind': {'path': '$invitation_details', 'preserveNullAndEmptyArrays': False}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'client_details'}},
        {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'first_name': {'$ifNull': ['$client_details.first_name', '']}, 'last_name': {'$ifNull': ['$client_details.last_name', '']}}},
        {'$sort': {'invitation_details.updated_at': -1}},
        {
            '$group': {
                '_id': '$user_details._id',
                'name': {'$first': {'$concat': [{'$ifNull': ['$client_details.first_name', '']}, ' ', {'$ifNull': ['$client_details.last_name', '']}]}},
                'email': {'$first': '$user_details.email'},
                'image_uri': {'$first': {'$ifNull': ['$client_details.image_uri', '']}},
                'role': {'$first': '$invitation_details.invitation_type'},
                'cohort_details': {'$push': '$cohort_info'},
                'date_added': {'$first': '$invitation_details.created_at'},
                'status': {
                    '$first': {
                        '$cond': {
                            'if': {'$and': [{'$in': ['$user_details.checkpoint', ['ACCOUNT_DETAILS', 'PROFILE_DETAILS', 'COMPLETE']]}]},
                            'then': '$user_details.account_status',
                            'else': {'$cond': {'if': {'$gt': [current_timestamp, '$invitation_details.invitee.token_expiry']}, 'then': 'EXPIRED', 'else': 'INVITATION_SENT'}},
                        }
                    }
                },
                'org_unit_status': {'$first': '$status'},
                'first_name': {'$first': {'$ifNull': ['$client_details.first_name', '']}},
                'last_name': {'$first': {'$ifNull': ['$client_details.last_name', '']}},
            }
        },
    ]


def get_department_cohort_aggregation_query(current_date_timestamp: int, department_id: str):
    return [
        {'$match': {'department_id': department_id, 'is_deleted': False}},
        {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'department_id', 'foreignField': '_id', 'as': 'department_details'}},
        {'$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.SKILLS,
                'let': {'skill_ids': '$skills'},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$skill_ids']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'skill_details',
            }
        },
        {
            '$lookup': {
                'from': Collections.FLEXTERN_PROJECTS,
                'let': {'cohort_id': '$_id'},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$cohort_id', '$$cohort_id']}, {'$eq': ['$is_deleted', False]}]}}},
                    {'$facet': {'total': [{'$match': {'$expr': {'$and': [{'$eq': ['$status', enums.ProjectLevel1Status.OPEN]}]}}}, {'$project': {'_id': 1}}]}},
                    {'$project': {'active_projects': '$active', 'total_projects': '$total', 'roles': '$roles'}},
                ],
                'as': 'projects_stats',
            }
        },
        {
            '$addFields': {
                'status': {'$cond': {'if': {'$lte': ['$end_date', current_date_timestamp]}, 'then': enums.CohortStatus.COMPLETED, 'else': '$status'}},
                'total_universities': {'$arrayElemAt': [{'$ifNull': ['$talents_stats.universities_count', []]}, 0]},
            }
        },
        {
            '$project': {
                '_id': 1,
                'name': 1,
                'status': 1,
                'key_skills': '$skill_details.name',
                'total_project_count': {'$size': {'$ifNull': ['$projects_stats.total_projects', []]}},
                'end_date': 1,
                'start_date': 1,
                'department_name': '$department_details.name',
            }
        },
    ]


def get_department_dept_admin_aggregation_query(current_timestamp: int, department_id: str, user_id: str):
    return [
        {'$match': {'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT, 'org_unit.unit_id': department_id, 'assigned_to.entity_type': enums.Entities.CLIENT}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {'$match': {'user_details._id': {'$ne': user_id}}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_INVITATION,
                'let': {'user_email': '$user_details.email'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$and': [{'$eq': ['$invitee.email', '$$user_email']}, {'$eq': ['$is_deleted', False]}, {'$eq': ['$invitation_type', enums.InvitationType.DEPARTMENT_ADMIN.value]}]
                            }
                        }
                    }
                ],
                'as': 'invitation_details',
            }
        },
        {'$unwind': {'path': '$invitation_details', 'preserveNullAndEmptyArrays': False}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'client_details'}},
        {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'first_name': {'$ifNull': ['$client_details.first_name', '']}, 'last_name': {'$ifNull': ['$client_details.last_name', '']}}},
        {'$sort': {'invitation_details.updated_at': -1}},
        {
            '$project': {
                '_id': '$user_details._id',
                'name': {'$concat': ['$first_name', ' ', '$last_name']},
                'email': '$user_details.email',
                'image_uri': {'$ifNull': ['$client_details.image_uri', '']},
                'role': '$invitation_details.invitation_type',
                'date_added': '$invitation_details.created_at',
                'org_unit_status': '$status',
                'status': {
                    '$cond': {
                        'if': {
                            # Check if user_details exists and checkpoint indicates signup completion
                            '$and': [
                                {'$ifNull': ['$user_details', False]},
                                {'$in': ['$user_details.checkpoint', [enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.COMPLETE.value]]},
                            ]
                        },
                        'then': '$user_details.account_status',  # User signed up, use their account status
                        'else': {
                            # User hasn't signed up, check invitation status based on expiry
                            '$cond': {
                                'if': {'$gt': [current_timestamp, '$invitation_details.invitee.token_expiry']},  # Compare current time with token expiry
                                'then': enums.UserListStatus.EXPIRED.value,  # Invitation expired
                                'else': enums.UserListStatus.INVITATION_SENT.value,  # Invitation still valid
                            }
                        },
                    }
                },
                'first_name': '$client_details.first_name',
                'last_name': '$client_details.last_name',
            }
        },
    ]


def get_cohort_project_list_aggregation_query(user_id: str, org_slug_id: str, current_timestamp: int, project_page: int = 1, project_page_size: int = 10) -> list[dict[str, Any]]:
    return [
        {'$lookup': {'from': Collections.USERS, 'let': {'user_id': user_id}, 'pipeline': [{'$match': {'$expr': {'$eq': ['$_id', '$$user_id']}}}], 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': False}},
        {
            '$lookup': {
                'from': Collections.APP_ROLES,
                'let': {'app_roles': {'$ifNull': ['$user_details.app_roles', []]}},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$app_roles']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'app_roles',
            }
        },
        {
            '$lookup': {
                'from': Collections.USER_ORGANIZATION_SCOPE,
                'let': {'user_id': '$user_details._id'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {'$eq': ['$assigned_to.entity_id', '$$user_id']},
                            'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT,
                            'is_deleted': False,
                            'status': enums.OrganizationUnitStatus.ACTIVE,
                        }
                    },
                    {'$project': {'department_id': '$org_unit.unit_id', '_id': 0}},
                ],
                'as': 'department_scope',
            }
        },
        {
            '$addFields': {
                'status': {
                    '$cond': {'if': {'$and': [{'$lte': ['$end_date', current_timestamp]}, {'$eq': ['$status', enums.CohortStatus.ACTIVE]}]}, 'then': enums.CohortStatus.COMPLETED, 'else': '$status'}
                }
            }
        },
        {
            '$match': {
                'org_slug_id': org_slug_id,
                '$or': [
                    {'app_roles.name': enums.Role.CORPORATE_ADMIN},
                    {'$and': [{'app_roles.name': enums.Role.DEPARTMENT_ADMIN}, {'$expr': {'$in': ['$department_id', '$department_scope.department_id']}}]},
                ],
                'status': enums.OrganizationUnitStatus.ACTIVE,
            }
        },
        {'$sort': {'created_at': -1}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_PROJECTS,
                'let': {'cohort_id': '$_id'},
                'pipeline': [
                    {'$match': {'$expr': {'$eq': ['$cohort_id', '$$cohort_id']}}},
                    {'$project': {'details.name': 1, 'created_at': 1, 'status': 1, 'cohort_id': 1}},
                    {'$sort': {'details.name': 1}},  # sort by project name ascending
                    {'$facet': {'data': [{'$skip': (project_page - 1) * project_page_size}, {'$limit': project_page_size + 1}], 'total_count': [{'$count': 'total'}]}},
                    {
                        '$addFields': {
                            'metadata': {
                                'current_page': project_page,
                                'page_size': project_page_size,
                                'total_records': {'$ifNull': [{'$arrayElemAt': ['$total_count.total', 0]}, 0]},
                                'has_next_page': {'$gt': [{'$size': '$data'}, project_page_size]},
                            }
                        }
                    },
                    {'$project': {'data': {'$slice': ['$data', project_page_size]}, 'metadata': 1}},
                ],
                'as': 'projects',
            }
        },
        {'$unwind': {'path': '$projects', 'preserveNullAndEmptyArrays': False}},
        {'$project': {'name': 1, 'created_at': 1, 'status': 1, 'projects': 1}},
    ]


# pylint: disable=too-many-arguments, too-many-positional-arguments, too-many-locals
def get_talent_list_aggregation_query(
    org_slug_id: str,
    current_timestamp: int,
    department_ids: Optional[list[str]] = None,
    department_filter: Optional[list[str]] = None,
    cohort_filter: Optional[list[str]] = None,
    status_filter: Optional[list[str]] = None,
    page: int = 1,
    page_size: int = 10,
):

    if department_ids is None:
        department_ids = []

    pipeline = [
        {'$match': {'assigned_to.entity_type': enums.Entity.TALENT.value, 'status': enums.OrganizationUnitStatus.ACTIVE.value, 'is_deleted': False, 'org_slug_id': org_slug_id}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
        {'$unwind': {'path': '$talent_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.COHORT,
                'let': {'unit_id': '$org_unit.unit_id', 'unit_type': '$org_unit.unit_type'},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$is_deleted', False]}, {'$eq': ['$_id', '$$unit_id']}, {'$eq': ['$$unit_type', enums.OrganizationUnitType.COHORT.value]}]}}},
                    {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'department_id', 'foreignField': '_id', 'as': 'dept_info'}},
                    {'$unwind': {'path': '$dept_info', 'preserveNullAndEmptyArrays': True}},
                    {'$match': {'dept_info.status': enums.OrganizationUnitStatus.ACTIVE.value, 'dept_info.is_deleted': False}},
                ],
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
                                    'if': {
                                        '$and': [
                                            {'$eq': ['$$unit_type', enums.OrganizationUnitType.DEPARTMENT.value]},
                                            {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE.value]},
                                            {'$eq': ['$is_deleted', False]},
                                        ]
                                    },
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
        {'$match': {'$expr': {'$or': [{'$eq': [department_ids, []]}, {'$in': ['$department_details._id', department_ids]}]}}},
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
                                    {'$eq': ['$is_deleted', False]},
                                    {'$or': [{'$eq': ['$invitee.user_id', '$$talent_id']}, {'$eq': ['$invitee.user_id', '$$email']}]},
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
                'pipeline': [
                    {'$match': {'$expr': {'$eq': ['$_id', '$$project_id_from_team_info']}}},
                    {'$lookup': {'from': Collections.COHORT, 'localField': 'cohort_id', 'foreignField': '_id', 'as': 'cohort_info'}},
                    {'$unwind': {'path': '$cohort_info', 'preserveNullAndEmptyArrays': True}},
                    {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'cohort_info.department_id', 'foreignField': '_id', 'as': 'dept_info'}},
                    {'$unwind': {'path': '$dept_info', 'preserveNullAndEmptyArrays': True}},
                    {
                        '$match': {
                            '$and': [
                                {'cohort_info.status': enums.CohortStatus.ACTIVE.value},
                                {'cohort_info.is_deleted': False},
                                {'dept_info.status': enums.OrganizationUnitStatus.ACTIVE.value},
                                {'dept_info.is_deleted': False},
                            ]
                        }
                    },
                ],
                'as': 'project_details',
            }
        },
        {'$unwind': {'path': '$project_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_by.entity_id', 'foreignField': '_id', 'as': 'assigned_by_details'}},
        {'$unwind': {'path': '$assigned_by_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'assigned_by_details.app_roles', 'foreignField': '_id', 'as': 'assigned_by_app_roles'}},
        {'$unwind': {'path': '$assigned_by_app_roles', 'preserveNullAndEmptyArrays': True}},
        {
            '$addFields': {
                'talent_status': {
                    '$switch': {
                        'branches': [
                            # User is Removed
                            {
                                'case': {'$in': ['$user_details.account_status', [enums.AccountStatus.BLOCKED.value, enums.AccountStatus.INACTIVE.value, enums.AccountStatus.RESTRICTED.value]]},
                                'then': enums.TalentStatus.REMOVED.value,
                            },
                            # Project Completed
                            {
                                'case': {
                                    '$and': [{'$eq': ['$project_details.status', enums.ProjectLevel1Status.COMPLETED.value]}, {'$eq': ['$user_details.checkpoint', enums.Checkpoint.COMPLETE.value]}]
                                },
                                'then': enums.TalentStatus.PROJECT_COMPLETED.value,
                            },
                            # Ongoing
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': [{'$ifNull': ['$project_details._id', None]}, None]},
                                        {'$lte': ['$project_details.details.expected_start_date', current_timestamp]},
                                        {'$eq': ['$user_details.checkpoint', enums.Checkpoint.COMPLETE.value]},
                                    ]
                                },
                                'then': enums.TalentStatus.ONGOING_PROJECT.value,
                            },
                            # Assigned to Project
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$project_details', None]},
                                        {'$ne': [{'$ifNull': ['$project_details._id', None]}, None]},
                                        {'$eq': ['$user_details.checkpoint', enums.Checkpoint.COMPLETE.value]},
                                    ]
                                },
                                'then': enums.TalentStatus.ASSIGNED_TO_PROJECT.value,
                            },
                            # Assigned to Cohort - check that cohort exists and has valid data
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$cohort_details', None]},
                                        {'$ne': [{'$ifNull': ['$cohort_details._id', None]}, None]},
                                        {'$in': ['$user_details.checkpoint', [enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.COMPLETE.value]]},
                                    ]
                                },
                                'then': enums.TalentStatus.ASSIGNED_TO_COHORT.value,
                            },
                            # Assigned to Department - check if user has department assignment
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$department_details', None]},
                                        {'$ne': [{'$ifNull': ['$department_details._id', None]}, None]},
                                        {'$in': ['$user_details.checkpoint', [enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.COMPLETE.value]]},
                                    ]
                                },
                                'then': enums.TalentStatus.ASSIGNED_TO_DEPARTMENT.value,
                            },
                            # Invited
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$invitation_details', None]},
                                        {'$lte': [{'$subtract': [current_timestamp, '$invitation_details.created_at']}, int(timedelta(days=7).total_seconds() * 1000)]},
                                    ]
                                },
                                'then': enums.TalentStatus.INVITED.value,
                            },
                            # Invite Expired
                            {
                                'case': {
                                    '$and': [
                                        {'$ne': ['$invitation_details', None]},
                                        {'$gt': [{'$subtract': [current_timestamp, '$invitation_details.created_at']}, int(timedelta(days=7).total_seconds() * 1000)]},
                                    ]
                                },
                                'then': enums.TalentStatus.INVITE_EXPIRED.value,
                            },
                        ],
                        'default': enums.TalentStatus.UNASSIGNED.value,
                    }
                }
            }
        },
        {'$addFields': {'cohort_info': {'cohort_name': '$cohort_details.name', 'cohort_id': '$cohort_details._id'}}},
        {
            '$group': {
                '_id': '$user_details._id',
                'talent_details': {'$first': '$talent_details'},
                'user_details': {'$first': '$user_details'},
                'cohort_details': {'$addToSet': '$cohort_details'},
                'department_details': {'$first': '$department_details'},
                'invitation_details': {'$first': '$invitation_details'},
                'talent_status': {'$first': '$talent_status'},
                'cohort_info': {'$addToSet': {'$cond': [{'$and': [{'$ne': ['$cohort_info', None]}, {'$ne': ['$cohort_info', {}]}]}, '$cohort_info', '$$REMOVE']}},
            }
        },
        {
            '$match': {
                '$expr': {
                    '$and': [
                        {
                            '$or': [
                                {'$eq': [department_filter, None]},
                                {'$in': [{'$ifNull': ['$department_details.department_name', enums.TalentStatus.UNASSIGNED.value]}, {'$ifNull': [department_filter, []]}]},
                            ]
                        },
                        {
                            '$or': [
                                {'$eq': [cohort_filter, None]},
                                {
                                    '$or': [
                                        {'$and': [{'$eq': [{'$size': {'$ifNull': ['$cohort_info', []]}}, 0]}, {'$in': ['UNASSIGNED', {'$ifNull': [cohort_filter, []]}]}]},
                                        {
                                            '$gt': [
                                                {
                                                    '$size': {
                                                        '$setIntersection': [
                                                            {'$ifNull': [{'$map': {'input': '$cohort_info', 'as': 'c', 'in': '$$c.cohort_name'}}, []]},
                                                            {'$ifNull': [cohort_filter, []]},
                                                        ]
                                                    }
                                                },
                                                0,
                                            ]
                                        },
                                    ]
                                },
                            ]
                        },
                        {'$or': [{'$eq': [status_filter, None]}, {'$in': [{'$ifNull': ['$talent_status', enums.TalentStatus.UNASSIGNED.value]}, {'$ifNull': [status_filter, []]}]}]},
                    ]
                }
            }
        },
        {
            '$facet': {
                'talents': [
                    {
                        '$project': {
                            '_id': 1,
                            'talent_id': '$user_details._id',
                            'first_name': '$talent_details.first_name',
                            'last_name': '$talent_details.last_name',
                            'email': '$user_details.email',
                            'image_uri': '$talent_details.image_uri',
                            'department_id': '$department_details._id',
                            'department_name': '$department_details.department_name',
                            # 'cohort_name': '$cohort_details.name',
                            # 'cohort_id': '$cohort_details._id',
                            'cohort_details': '$cohort_info',
                            'status': '$talent_status',
                            'joined_at': {'$ifNull': ['$invitation_details.created_at', '$user_details.created_at']},
                            'assigned_by_role': '$assigned_by_app_roles.name',
                            'can_delete': {
                                '$in': ['$talent_status', [enums.TalentStatus.ASSIGNED_TO_DEPARTMENT.value, enums.TalentStatus.ASSIGNED_TO_COHORT.value, enums.TalentStatus.ONGOING_PROJECT.value]]
                            },
                        }
                    },
                    {'$sort': {'joined_at': -1}},
                    {'$skip': (page - 1) * page_size},
                    {'$limit': page_size},
                ],
                'total_count': [{'$count': 'count'}],
                'department_counts': [
                    {'$project': {'department_name': {'$ifNull': ['$department_details.department_name', enums.TalentStatus.UNASSIGNED.value]}}},
                    {'$group': {'_id': '$department_name', 'count': {'$sum': 1}}},
                    {'$project': {'department_name': '$_id', 'count': 1, '_id': 0}},
                ],
                'cohort_counts': [
                    {'$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}},
                    {'$project': {'cohort_name': {'$ifNull': ['$cohort_details.name', enums.TalentStatus.UNASSIGNED.value]}}},
                    {'$group': {'_id': '$cohort_name', 'count': {'$sum': 1}}},
                    {'$project': {'cohort_name': '$_id', 'count': 1, '_id': 0}},
                ],
                'status_counts': [
                    {'$project': {'status': {'$ifNull': ['$talent_status', enums.TalentStatus.UNASSIGNED.value]}}},
                    {'$group': {'_id': '$status', 'count': {'$sum': 1}}},
                    {'$project': {'status': '$_id', 'count': 1, '_id': 0}},
                ],
            }
        },
    ]

    return pipeline


def get_user_history_aggregation_query(user_id: str):
    pipeline = [
        {'$match': {'assigned_to.entity_id': user_id}},
        # Lookup assigned_to talent info (when assigned_to is TALENT)
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'assigned_to_talent_info'}},
        {'$unwind': {'path': '$assigned_to_talent_info', 'preserveNullAndEmptyArrays': True}},
        # Lookup assigned_to user info (for both TALENT and CLIENT)
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'assigned_to_user_info'}},
        {'$unwind': {'path': '$assigned_to_user_info', 'preserveNullAndEmptyArrays': True}},
        # Lookup assigned_to client info (when assigned_to is CLIENT)
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'assigned_to_client_info'}},
        {'$unwind': {'path': '$assigned_to_client_info', 'preserveNullAndEmptyArrays': True}},
        # Lookup assigned_by user info (always CLIENT)
        {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_by.entity_id', 'foreignField': '_id', 'as': 'assigned_by_user_info'}},
        {'$unwind': {'path': '$assigned_by_user_info', 'preserveNullAndEmptyArrays': True}},
        # Lookup assigned_by client info
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_by.entity_id', 'foreignField': 'user_id', 'as': 'assigned_by_client_info'}},
        {'$unwind': {'path': '$assigned_by_client_info', 'preserveNullAndEmptyArrays': True}},
        # Lookup assigned_by client app roles
        {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'assigned_by_user_info.app_roles', 'foreignField': '_id', 'as': 'assigned_by_app_roles'}},
        {'$unwind': {'path': '$assigned_by_app_roles', 'preserveNullAndEmptyArrays': True}},
        # Lookup cohort details
        {
            '$lookup': {
                'from': Collections.COHORT,
                'let': {'unit_id': '$org_unit.unit_id', 'unit_type': '$org_unit.unit_type'},
                'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$is_deleted', False]}, {'$eq': ['$_id', '$$unit_id']}, {'$eq': ['$$unit_type', enums.OrganizationUnitType.COHORT.value]}]}}}],
                'as': 'cohort_details',
            }
        },
        {'$unwind': {'path': '$cohort_details', 'preserveNullAndEmptyArrays': True}},
        # Lookup department details
        {
            '$lookup': {
                'from': Collections.DEPARTMENT,
                'let': {'unit_id': '$org_unit.unit_id', 'unit_type': '$org_unit.unit_type'},
                'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$is_deleted', False]}, {'$eq': ['$_id', '$$unit_id']}, {'$eq': ['$$unit_type', enums.OrganizationUnitType.DEPARTMENT.value]}]}}}],
                'as': 'department_details',
            }
        },
        {'$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}},
        # Lookup project details
        {
            '$lookup': {
                'from': Collections.FLEXTERN_PROJECTS,
                'let': {'unit_id': '$org_unit.unit_id', 'unit_type': '$org_unit.unit_type'},
                'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$is_deleted', False]}, {'$eq': ['$_id', '$$unit_id']}, {'$eq': ['$$unit_type', enums.OrganizationUnitType.PROJECT.value]}]}}}],
                'as': 'project_details',
            }
        },
        {'$unwind': {'path': '$project_details', 'preserveNullAndEmptyArrays': True}},
        # Project the final result
        {
            '$project': {
                'actions_performed_by': {
                    'client_id': '$assigned_by_user_info._id',
                    'client_first_name': '$assigned_by_client_info.first_name',
                    'client_last_name': '$assigned_by_client_info.last_name',
                    'client_app_role': '$assigned_by_app_roles.name',
                    'client_image_uri': '$assigned_by_client_info.image_uri',
                },
                'org_unit_type': '$org_unit.unit_type',
                'org_unit_name': {
                    '$cond': {
                        'if': {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.DEPARTMENT.value]},
                        'then': '$department_details.department_name',
                        'else': {'$cond': {'if': {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.PROJECT.value]}, 'then': '$project_details.details.name', 'else': '$cohort_details.name'}},
                    }
                },
                'action_performed_on': {
                    '$cond': {
                        'if': {'$eq': ['$assigned_to.entity_type', enums.Entity.TALENT.value]},
                        'then': {
                            'talent_id': '$assigned_to_talent_info.user_id',
                            'talent_first_name': '$assigned_to_talent_info.first_name',
                            'talent_last_name': '$assigned_to_talent_info.last_name',
                            'talent_email': '$assigned_to_user_info.email',
                            'talent_image_uri': '$assigned_to_talent_info.image_uri',
                        },
                        'else': {
                            'client_id': '$assigned_to_client_info.user_id',
                            'client_first_name': '$assigned_to_client_info.first_name',
                            'client_last_name': '$assigned_to_client_info.last_name',
                            'client_email': '$assigned_to_user_info.email',
                            'client_image_uri': '$assigned_to_client_info.image_uri',
                        },
                    }
                },
                'date': '$updated_at',
                'status': '$status',
            }
        },
        {'$sort': {'date': -1}},
    ]

    return pipeline


def get_cohort_details_aggregation_query(current_date_timestamp: int, cohort_id: str):
    return [
        {'$match': {'_id': cohort_id}},
        {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'department_id', 'foreignField': '_id', 'as': 'department_details'}},
        {'$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.SKILLS,
                'let': {'skill_ids': '$skills'},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$skill_ids']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'skill_details',
            }
        },
        {
            '$lookup': {
                'from': Collections.USER_ORGANIZATION_SCOPE,
                'let': {'cohort_id': '$_id'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$and': [
                                    {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.COHORT]},
                                    {'$eq': ['$org_unit.unit_id', '$$cohort_id']},
                                    {'$eq': ['$assigned_to.entity_type', enums.Role.TALENT]},
                                    {'$eq': ['$is_deleted', False]},
                                ]
                            }
                        }
                    },
                    {
                        '$facet': {
                            'active': [{'$match': {'$expr': {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE]}}}, {'$project': {'user_id': '$assigned_to.entity_id', '_id': 0}}],
                            'total': [{'$project': {'user_id': '$assigned_to.entity_id', '_id': 0}}],
                            'universities_count': [
                                {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'talent_details'}},
                                {'$group': {'_id': '$talent_details.educational_institute.institution', 'count': {'$sum': 1}}},
                            ],
                        }
                    },
                    {'$project': {'active_talents': '$active', 'total_talents': '$total', 'universities_count': '$universities_count'}},
                ],
                'as': 'talents_stats',
            }
        },
        {'$unwind': {'path': '$talents_stats', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.FLEXTERN_PROJECTS,
                'let': {'cohort_id': '$_id'},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$cohort_id', '$$cohort_id']}, {'$eq': ['$is_deleted', False]}]}}},
                    {
                        '$facet': {
                            'active': [
                                {'$match': {'$expr': {'$and': [{'$eq': ['$is_eligible_for_start', True]}, {'$eq': ['$status', enums.ProjectLevel1Status.OPEN]}]}}},
                                {'$project': {'name': 1, '_id': 0}},
                            ],
                            'total': [{'$match': {'$expr': {'$and': [{'$eq': ['$status', enums.ProjectLevel1Status.OPEN]}]}}}, {'$project': {'_id': 1}}],
                            'roles': [{'$match': {'$expr': {'$and': [{'$eq': ['$status', enums.ProjectLevel1Status.OPEN]}]}}}, {'$project': {'roles': 1, '_id': 0}}, {'$unwind': '$roles'}],
                        }
                    },
                    {'$project': {'active_projects': '$active', 'total_projects': '$total', 'roles': '$roles'}},
                ],
                'as': 'projects_stats',
            }
        },
        {'$unwind': {'path': '$projects_stats', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'created_by.entity_id', 'foreignField': 'user_id', 'as': 'created_by_client_details'}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'created_by.entity_id', 'foreignField': '_id', 'as': 'created_by_user_details'}},
        {'$unwind': {'path': '$created_by_client_details', 'preserveNullAndEmptyArrays': True}},
        {'$unwind': {'path': '$created_by_user_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$lookup': {
                'from': Collections.APP_ROLES,
                'let': {'app_roles': {'$ifNull': ['$created_by_user_details.app_roles', []]}},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$app_roles']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'created_by_user_details.role_details',
            }
        },
        {
            '$addFields': {
                'status': {
                    '$cond': {
                        'if': {'$and': [{'$lte': ['$end_date', current_date_timestamp]}, {'$eq': ['$status', enums.CohortStatus.ACTIVE]}]},
                        'then': enums.CohortStatus.COMPLETED,
                        'else': '$status',
                    }
                },
                'total_universities': {'$ifNull': ['$talents_stats.universities_count', []]},
            }
        },
        {'$lookup': {'from': Collections.FLEXTERN_TEAM_INFO, 'localField': '_id', 'foreignField': 'cohort_id', 'as': 'team_details'}},
        {
            '$project': {
                'cohort_name': '$name',
                'created_at': '$created_at',
                'department': {'name': '$department_details.department_name', '_id': '$department_details._id'},
                'key_skills': '$skill_details.name',
                'active_talent_count': {'$size': {'$ifNull': ['$talents_stats.active_talents', []]}},
                'total_talent_count': {'$size': {'$ifNull': ['$talents_stats.total_talents', []]}},
                'total_university_count': {'$size': {'$ifNull': ['$total_universities', []]}},
                'active_project_count': {'$size': {'$ifNull': ['$projects_stats.active_projects', []]}},
                'total_project_count': {'$size': {'$ifNull': ['$projects_stats.total_projects', []]}},
                'total_team_count': {'$size': {'$ifNull': ['$team_details', []]}},
                'total_roles_count': {'$size': {'$ifNull': ['$projects_stats.roles', []]}},
                'created_by': {
                    'first_name': '$created_by_client_details.first_name',
                    'last_name': '$created_by_client_details.last_name',
                    'email': '$created_by_user_details.email',
                    'image_uri': '$created_by_client_details.image_uri',
                    'role': {'$arrayElemAt': ['$created_by_user_details.role_details.name', 0]},
                },
                'status': '$status',
                'start_date': '$start_date',
                'end_date': '$end_date',
                'date_duration': {'$dateDiff': {'startDate': {'$toDate': '$start_date'}, 'endDate': {'$toDate': '$end_date'}, 'unit': 'week'}},
            }
        },
    ]
