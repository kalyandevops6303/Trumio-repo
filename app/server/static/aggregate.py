from typing import Any

from app.server.static import enums
from app.server.static.collections import Collections


def get_user_permissions_aggregate(user_id: Any, user_app_roles: Any, endpoint: str, method: str) -> list[dict[str, Any]]:
    user_id = str(user_id) if user_id is not None else ''
    user_app_roles = user_app_roles if isinstance(user_app_roles, list) else []

    return [
        {'$match': {'_id': user_id}},
        {'$lookup': {'from': Collections.FEATURES, 'pipeline': [{'$match': {'is_deleted': False, 'apis.endpoint': endpoint, 'apis.method': method}}], 'as': 'features'}},
        {
            '$lookup': {
                'from': Collections.FEATURE_MAPPING,
                'let': {'user_id': '$_id', 'feature_ids': '$features._id'},
                'pipeline': [{'$match': {'is_deleted': False, '$expr': {'$and': [{'$eq': ['$user_id', '$$user_id']}, {'$in': ['$feature_id', {'$ifNull': ['$$feature_ids', []]}]}]}}}],
                'as': 'feature_mappings',
            }
        },
        {
            '$addFields': {
                'feature_accessible': {
                    '$or': [
                        {'$eq': [{'$size': '$features'}, 0]},
                        {'$gt': [{'$size': {'$setIntersection': [{'$ifNull': ['$features._id', []]}, {'$ifNull': ['$feature_mappings.feature_id', []]}]}}, 0]},
                    ]
                }
            }
        },
        {'$lookup': {'from': Collections.API_PERMISSIONS, 'pipeline': [{'$match': {'is_deleted': False, 'endpoint': endpoint, 'method': method}}], 'as': 'api_permissions'}},
        {
            '$lookup': {
                'from': Collections.APP_ROLES_PERMISSIONS,
                'pipeline': [{'$match': {'app_role_id': {'$in': user_app_roles}}}, {'$project': {'permission_id': 1, '_id': 0}}],
                'as': 'user_permissions',
            }
        },
        {
            '$addFields': {
                'api_accessible': {'$gt': [{'$size': {'$setIntersection': ['$api_permissions.permission_id', '$user_permissions.permission_id']}}, 0]},
                'api_configured': {'$gt': [{'$size': '$api_permissions'}, 0]},
            }
        },
        {'$project': {'feature_accessible': 1, 'api_accessible': 1, 'api_configured': 1, '_id': 1}},
    ]


TALENT_INFO: list[dict[str, Any]] = [
    {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'availability'}},
    {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
    {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'role', 'foreignField': '_id', 'as': 'role'}},
    {'$unwind': {'path': '$role', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'role': {'$ifNull': ['$role', {}]}}},
    # location start
    {
        '$addFields': {
            'current_residency': {
                '$cond': [
                    {
                        '$and': [
                            {'$eq': ['$current_residency.country', '']},
                            {'$eq': ['$current_residency.zip_code', '']},
                            {'$eq': ['$current_residency.house_number', '']},
                            {'$eq': ['$current_residency.street_address', '']},
                        ]
                    },
                    {},
                    '$current_residency',
                ]
            }
        }
    },
    {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'current_residency.country', 'foreignField': '_id', 'as': 'current_residency.country'}},
    {'$unwind': {'path': '$current_residency.country', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.STATES, 'localField': 'current_residency.state', 'foreignField': '_id', 'as': 'current_residency.state'}},
    {'$unwind': {'path': '$current_residency.state', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.CITIES, 'localField': 'current_residency.city', 'foreignField': '_id', 'as': 'current_residency.city'}},
    {'$unwind': {'path': '$current_residency.city', 'preserveNullAndEmptyArrays': True}},
    # location end
    # expertise start
    {'$lookup': {'from': Collections.SKILLS, 'localField': 'expertise.skills', 'foreignField': '_id', 'as': 'expertise.skills'}},
    {'$lookup': {'from': Collections.TOOLS, 'localField': 'expertise.tools', 'foreignField': '_id', 'as': 'expertise.tools'}},
    {'$lookup': {'from': Collections.CERTIFICATES, 'localField': 'expertise.certificates', 'foreignField': '_id', 'as': 'expertise.certificates'}},
    # expertise end
    # availability start
    {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'availability.timezone', 'foreignField': '_id', 'as': 'availability.timezone'}},
    {'$unwind': {'path': '$availability.timezone', 'preserveNullAndEmptyArrays': True}},
    # availability end
    # currency preference start
    {'$lookup': {'from': Collections.CURRENCY, 'localField': 'currency_preference', 'foreignField': '_id', 'as': 'currency_preference'}},
    {'$unwind': {'path': '$currency_preference', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'currency_preference': {'$ifNull': ['$currency_preference', {}]}}},
    # currency preference end
    # languages start
    {'$lookup': {'from': Collections.LANGUAGES, 'localField': 'languages_read', 'foreignField': '_id', 'as': 'languages_read'}},
    {'$lookup': {'from': Collections.LANGUAGES, 'localField': 'languages_speak', 'foreignField': '_id', 'as': 'languages_speak'}},
    {'$lookup': {'from': Collections.LANGUAGES, 'localField': 'languages_write', 'foreignField': '_id', 'as': 'languages_write'}},
    # languages end
    # education institutes starts
    {'$unwind': {'path': '$educational_institute', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.EDUCATION_INSTITUTES, 'localField': 'educational_institute.institution', 'foreignField': '_id', 'as': 'educational_institute.institution'}},
    {'$unwind': {'path': '$educational_institute.institution', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.EDUCATION, 'localField': 'educational_institute.education', 'foreignField': '_id', 'as': 'educational_institute.education'}},
    {'$unwind': {'path': '$educational_institute.education', 'preserveNullAndEmptyArrays': True}},
    {'$group': {'_id': '$_id', 'educational_institute': {'$push': '$educational_institute'}, 'fields': {'$first': '$$ROOT'}}},
    {'$replaceRoot': {'newRoot': {'$mergeObjects': ['$fields', {'educational_institute': '$educational_institute'}]}}},
    {'$addFields': {'educational_institute': {'$cond': [{'$eq': ['$educational_institute', [{}]]}, [], '$educational_institute']}}},
    # education ends
]
TALENT_FLEXTERN_INFO: list[dict[str, Any]] = [
    {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'availability'}},
    {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
    {'$lookup': {'from': Collections.TALENT_ROLES, 'localField': 'role', 'foreignField': '_id', 'as': 'role'}},
    {'$unwind': {'path': '$role', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'role': {'$ifNull': ['$role', {}]}}},
    # location start
    {
        '$addFields': {
            'current_residency': {
                '$cond': [
                    {
                        '$and': [
                            {'$eq': ['$current_residency.country', '']},
                            {'$eq': ['$current_residency.zip_code', '']},
                            {'$eq': ['$current_residency.house_number', '']},
                            {'$eq': ['$current_residency.street_address', '']},
                        ]
                    },
                    {},
                    '$current_residency',
                ]
            }
        }
    },
    {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'current_residency.country', 'foreignField': '_id', 'as': 'current_residency.country'}},
    {'$unwind': {'path': '$current_residency.country', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.STATES, 'localField': 'current_residency.state', 'foreignField': '_id', 'as': 'current_residency.state'}},
    {'$unwind': {'path': '$current_residency.state', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.CITIES, 'localField': 'current_residency.city', 'foreignField': '_id', 'as': 'current_residency.city'}},
    {'$unwind': {'path': '$current_residency.city', 'preserveNullAndEmptyArrays': True}},
    # location end
    # expertise start
    {'$lookup': {'from': Collections.SKILLS, 'localField': 'expertise.skills', 'foreignField': '_id', 'as': 'expertise.skills'}},
    {'$lookup': {'from': Collections.TOOLS, 'localField': 'expertise.tools', 'foreignField': '_id', 'as': 'expertise.tools'}},
    {'$lookup': {'from': Collections.CERTIFICATES, 'localField': 'expertise.certificates', 'foreignField': '_id', 'as': 'expertise.certificates'}},
    # expertise end
    # availability start
    {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'availability.timezone', 'foreignField': '_id', 'as': 'availability.timezone'}},
    {'$unwind': {'path': '$availability.timezone', 'preserveNullAndEmptyArrays': True}},
    # availability end
    # currency preference start
    {'$lookup': {'from': Collections.CURRENCY, 'localField': 'currency_preference', 'foreignField': '_id', 'as': 'currency_preference'}},
    {'$unwind': {'path': '$currency_preference', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'currency_preference': {'$ifNull': ['$currency_preference', {}]}}},
    # currency preference end
    # languages start
    {'$lookup': {'from': Collections.LANGUAGES, 'localField': 'languages_read', 'foreignField': '_id', 'as': 'languages_read'}},
    {'$lookup': {'from': Collections.LANGUAGES, 'localField': 'languages_speak', 'foreignField': '_id', 'as': 'languages_speak'}},
    {'$lookup': {'from': Collections.LANGUAGES, 'localField': 'languages_write', 'foreignField': '_id', 'as': 'languages_write'}},
    # languages end
    {'$lookup': {'from': Collections.EDUCATION_INSTITUTES, 'localField': 'educational_institute.institution', 'foreignField': '_id', 'as': 'educational_institute.institution'}},
    {'$unwind': {'path': '$educational_institute.institution', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.EDUCATION, 'localField': 'educational_institute.education', 'foreignField': '_id', 'as': 'educational_institute.education'}},
    {'$unwind': {'path': '$educational_institute.education', 'preserveNullAndEmptyArrays': True}},
    # other education institutes starts
    {'$unwind': {'path': '$other_educational_institutes', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.EDUCATION_INSTITUTES, 'localField': 'other_educational_institutes.institution', 'foreignField': '_id', 'as': 'other_educational_institutes.institution'}},
    {'$unwind': {'path': '$other_educational_institutes.institution', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.EDUCATION, 'localField': 'other_educational_institutes.education', 'foreignField': '_id', 'as': 'other_educational_institutes.education'}},
    {'$unwind': {'path': '$other_educational_institutes.education', 'preserveNullAndEmptyArrays': True}},
    {'$group': {'_id': '$_id', 'other_educational_institutes': {'$push': '$other_educational_institutes'}, 'fields': {'$first': '$$ROOT'}}},
    {'$replaceRoot': {'newRoot': {'$mergeObjects': ['$fields', {'other_educational_institutes': '$other_educational_institutes'}]}}},
    {'$addFields': {'other_educational_institutes': {'$cond': [{'$eq': ['$other_educational_institutes', [{}]]}, [], '$other_educational_institutes']}}},
    # education ends
]

CLIENT_INFO: list[dict[str, Any]] = [
    {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'availability'}},
    {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
    # company industry start
    {'$lookup': {'from': Collections.COMPANY_INDUSTRIES, 'localField': 'company_industry', 'foreignField': '_id', 'as': 'company_industry'}},
    {'$unwind': {'path': '$company_industry', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'company_industry': {'$ifNull': ['$company_industry', {}]}}},
    # company industry end
    # location start
    {
        '$addFields': {
            'office_address': {
                '$cond': [
                    {
                        '$and': [
                            {'$eq': ['$office_address.country', '']},
                            {'$eq': ['$office_address.zip_code', '']},
                            {'$eq': ['$office_address.house_number', '']},
                            {'$eq': ['$office_address.street_address', '']},
                        ]
                    },
                    {},
                    '$office_address',
                ]
            }
        }
    },
    {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'office_address.country', 'foreignField': '_id', 'as': 'office_address.country'}},
    {'$unwind': {'path': '$office_address.country', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.STATES, 'localField': 'office_address.state', 'foreignField': '_id', 'as': 'office_address.state'}},
    {'$unwind': {'path': '$office_address.state', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.CITIES, 'localField': 'office_address.city', 'foreignField': '_id', 'as': 'office_address.city'}},
    {'$unwind': {'path': '$office_address.city', 'preserveNullAndEmptyArrays': True}},
    # location end
    # currency preference start
    {'$lookup': {'from': Collections.CURRENCY, 'localField': 'currency_preference', 'foreignField': '_id', 'as': 'currency_preference'}},
    {'$unwind': {'path': '$currency_preference', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'currency_preference': {'$ifNull': ['$currency_preference', {}]}}},
    # currency preference end
    # expertise start
    {'$lookup': {'from': Collections.SKILLS, 'localField': 'project_area_of_interest.skills', 'foreignField': '_id', 'as': 'project_area_of_interest.skills'}},
    {'$lookup': {'from': Collections.TOOLS, 'localField': 'project_area_of_interest.tools', 'foreignField': '_id', 'as': 'project_area_of_interest.tools'}},
    {'$lookup': {'from': Collections.PROJECT_AREA, 'localField': 'project_area_of_interest.area', 'foreignField': '_id', 'as': 'project_area_of_interest.area'}},
    {'$unwind': {'path': '$project_area_of_interest.area', 'preserveNullAndEmptyArrays': True}},
    {'$addFields': {'project_area_of_interest.area': {'$ifNull': ['$project_area_of_interest.area', {}]}}},
    # expertise end
    # availability start
    {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'availability.timezone', 'foreignField': '_id', 'as': 'availability.timezone'}},
    {'$unwind': {'path': '$availability.timezone', 'preserveNullAndEmptyArrays': True}},
    # availability end
    # education institutes starts
    # {'$unwind': {'path': '$educational_institute', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': 'education_institutes', 'localField': 'educational_institute.institution', 'foreignField': '_id', 'as': 'educational_institute.institution'}},
    {'$unwind': {'path': '$educational_institute.institution', 'preserveNullAndEmptyArrays': True}},
    # {'$lookup': {'from': 'education', 'localField': 'educational_institute.education', 'foreignField': '_id', 'as': 'educational_institute.education'}},
    # {'$unwind': {'path': '$educational_institute.education', 'preserveNullAndEmptyArrays': True}},
    {'$group': {'_id': '$_id', 'educational_institute': {'$push': '$educational_institute'}, 'fields': {'$first': '$$ROOT'}}},
    {'$replaceRoot': {'newRoot': {'$mergeObjects': ['$fields', {'educational_institute': '$educational_institute'}]}}},
    {'$addFields': {'educational_institute': {'$cond': [{'$eq': ['$educational_institute', [{}]]}, [], '$educational_institute']}}},
    # education institutes ends
]


def get_restricted_user_aggregate_query(base_property: str = '') -> list[dict[str, Any]]:
    local_field = f'{base_property}.user_id' if base_property != '' else 'user_id'
    result_field = f'{base_property}.user_details' if base_property != '' else 'user_details'

    aggregate_query: list[dict[str, Any]] = [
        {'$lookup': {'from': Collections.USERS, 'localField': local_field, 'foreignField': '_id', 'as': result_field}},
        {'$unwind': {'path': f'${result_field}', 'preserveNullAndEmptyArrays': True}},
        {'$match': {f'{result_field}.account_status': enums.AccountStatus.ACTIVE}},
    ]

    return aggregate_query


DEPARTMENT_DETAILS_PIPELINE: list[dict[str, Any]] = [
    {
        '$lookup': {
            'from': Collections.USERS,
            'let': {'creator_id': '$created_by.entity_id'},
            'pipeline': [{'$match': {'$expr': {'$eq': ['$user_id', '$$creator_id']}}}, {'$project': {'_id': 0, 'first_name': 1, 'last_name': 1, 'image_uri': 1}}],
            'as': 'creator_info',
        }
    },
    {'$unwind': {'path': '$creator_info', 'preserveNullAndEmptyArrays': True}},
    {'$lookup': {'from': Collections.COHORT, 'localField': '_id', 'foreignField': 'department_id', 'as': 'cohorts'}},
    {'$addFields': {'cohort_count': {'$size': '$cohorts'}}},
    {
        '$lookup': {
            'from': Collections.USER_ORGANIZATION_SCOPE,
            'let': {'department_id': '$_id'},
            'pipeline': [
                {
                    '$match': {
                        '$expr': {
                            '$and': [
                                {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.DEPARTMENT.value]},
                                {'$eq': ['$org_unit.unit_id', '$$department_id']},
                                {'$eq': ['$assigned_to.entity_type', enums.Entity.CLIENT.value]},
                                {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE.value]},
                            ]
                        }
                    }
                },
                {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'client_details'}},
                {'$unwind': {'path': '$client_details', 'preserveNullAndEmptyArrays': True}},
                {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
                {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
                {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'user_details.app_roles', 'foreignField': '_id', 'as': 'role_details'}},
                {'$match': {'role_details.name': {'$in': [enums.OrganisationUserRole.DEPARTMENT_ADMIN.value, enums.OrganisationUserRole.PROJECT_ADVISOR.value]}}},
                {
                    '$match': {
                        'user_details.account_status': enums.AccountStatus.ACTIVE,
                        'user_details.checkpoint': {'$in': [enums.Checkpoint.COMPLETE, enums.Checkpoint.ACCOUNT_DETAILS, enums.Checkpoint.PROFILE_DETAILS]},
                    }
                },
                {
                    '$project': {
                        '_id': '$user_details._id',
                        'first_name': '$client_details.first_name',
                        'last_name': '$client_details.last_name',
                        'image_uri': '$client_details.image_uri',
                        'email': '$user_details.email',
                    }
                },
            ],
            'as': 'department_users',
        }
    },
    {'$addFields': {'user_count': {'$size': '$department_users'}}},
    {
        '$lookup': {
            'from': Collections.USER_ORGANIZATION_SCOPE,
            'let': {'department_id': '$_id'},
            'pipeline': [
                {
                    '$match': {
                        '$expr': {
                            '$and': [
                                {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.DEPARTMENT.value]},
                                {'$eq': ['$org_unit.unit_id', '$$department_id']},
                                {'$eq': ['$assigned_to.entity_type', enums.Entity.TALENT.value]},
                                {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE.value]},
                            ]
                        }
                    }
                },
                {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
                {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
                {
                    '$match': {
                        'user_details.account_status': enums.AccountStatus.ACTIVE,
                        'user_details.checkpoint': {'$in': [enums.Checkpoint.COMPLETE, enums.Checkpoint.ACCOUNT_DETAILS, enums.Checkpoint.PROFILE_DETAILS]},
                    }
                },
            ],
            'as': 'talent_assignments',
        }
    },
    {'$addFields': {'talent_count': {'$size': '$talent_assignments'}}},
    {
        '$lookup': {
            'from': Collections.FLEXTERN_PROJECTS,
            'let': {'department_id': '$_id'},
            'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$department_id', '$$department_id']}]}}}],
            'as': 'projects',
        }
    },
    {'$addFields': {'project_count': {'$size': '$projects'}}},
]

DEPARTMENT_DETAILS_FIELDS = {'department_admins': '$department_users', 'user_count': 1, 'talent_count': 1, 'project_count': 1, 'creator_info': 1, 'cohort_count': 1}
