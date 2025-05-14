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
                'status': {'$cond': {'if': {'$lte': ['$end_date', current_date_timestamp]}, 'then': enums.CohortStatus.COMPLETED, 'else': '$status'}},
                'total_universities': {'$arrayElemAt': [{'$ifNull': ['$talents_stats.universities_count', []]}, 0]},
            }
        },
        {'$match': {'$expr': {'$in': ['$status', cohort_status_list]}}},
        {'$lookup': {'from': Collections.FLEXTERN_TEAM_INFO, 'localField': '_id', 'foreignField': 'cohort_id', 'as': 'team_details'}},
        {
            '$project': {
                'cohort_name': '$name',
                'department_name': '$department_details.department_name',
                'key_skills': '$skill_details.name',
                'active_talent_count': {'$size': {'$ifNull': ['$talents_stats.active_talents', []]}},
                'total_talent_count': {'$size': {'$ifNull': ['$talents_stats.total_talents', []]}},
                'total_university_count': '$total_universities.count',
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
