from typing import Any

import app.server.database.core_data as core_service
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.static.constants import TOTAL_MILLISECONDS_IN_A_DAY
from app.server.utils import date_utils


def aggregate_query_for_client_ongoing_projects() -> list[dict[str, Any]]:
    current_date_in_epochs = date_utils.get_current_timestamp()
    return [
        {'$match': {'status': enums.ProjectLevel1Status.OPEN.value, 'is_deleted': False}},
        {
            '$addFields': {
                'status': {
                    '$cond': {
                        'if': {'$and': [{'$eq': ['$is_eligible_for_start', True]}, {'$gte': [current_date_in_epochs, '$details.expected_start_date']}]},
                        'then': enums.ProjectLevel1Status.ON_GOING.value,
                        'else': '$status',
                    }
                }
            }
        },
        {'$match': {'status': enums.ProjectLevel1Status.ON_GOING.value}},
    ]


def aggregate_query_for_talent_ongoing_projects(user_id: str) -> list[dict[str, Any]]:
    current_date_in_epochs = date_utils.get_current_timestamp()
    return [
        # Match initial OPEN status
        {'$match': {'status': enums.ProjectLevel1Status.OPEN.value, 'is_deleted': False}},
        {
            '$lookup': {
                'from': Collections.PROJECT_DOCUMENTS,
                'let': {'id': '$_id', 'user_id': user_id, 'document_type': enums.DocumentTypes.NDA},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$project_id', '$$id']}, {'$in': ['$$user_id', '$signatures.user_id']}, {'$eq': ['$doc_type', '$$document_type']}]}}},
                    {'$unwind': {'path': '$signatures', 'preserveNullAndEmptyArrays': False}},
                    {'$match': {'$expr': {'$eq': ['$signatures.user_id', '$$user_id']}}},
                    {'$project': {'signatures': 1, '_id': 0}},
                ],
                'as': 'nda_document',
            }
        },
        {'$unwind': {'path': '$nda_document', 'preserveNullAndEmptyArrays': False}},
        {
            '$lookup': {
                'from': Collections.PROJECT_DOCUMENTS,
                'let': {'id': '$_id', 'user_id': user_id, 'document_type': enums.DocumentTypes.CONTRACT},
                'pipeline': [
                    {'$match': {'$expr': {'$and': [{'$eq': ['$project_id', '$$id']}, {'$in': ['$$user_id', '$signatures.user_id']}, {'$eq': ['$doc_type', '$$document_type']}]}}},
                    {'$unwind': {'path': '$signatures', 'preserveNullAndEmptyArrays': False}},
                    {'$match': {'$expr': {'$eq': ['$signatures.user_id', '$$user_id']}}},
                    {'$project': {'signatures': 1, '_id': 0}},
                ],
                'as': 'contract_document',
            }
        },
        {'$unwind': {'path': '$contract_document', 'preserveNullAndEmptyArrays': False}},
        {
            '$addFields': {
                'status': {
                    '$switch': {
                        'branches': [
                            {
                                'case': {
                                    '$and': [
                                        {'$eq': ['$nda_document.signatures.is_signed', True]},
                                        {'$eq': ['$contract_document.signatures.is_signed', True]},
                                        {'$gte': [current_date_in_epochs, '$details.expected_start_date']},
                                    ]
                                },
                                'then': enums.ProjectLevel1Status.ON_GOING.value,
                            }
                        ],
                        'default': '$status',
                    }
                }
            }
        },
        {'$match': {'status': enums.ProjectLevel1Status.ON_GOING.value}},
    ]


async def aggregate_query_for_talent_blocked_projects(token: dict[str, Any]) -> list[dict[str, Any]]:
    aggregate_query: list[dict[str, Any]] = []
    aggregate_query.extend(aggregate_query_for_talent_ongoing_projects(token['user_id']))
    default_feedback_result = []
    default_feedback_result.extend(
        [
            {'feedback_status': enums.FeedbackStatus.PENDING, 'feedback_type': enums.FeedbackType.PEER_TO_PEER},
            {'feedback_status': enums.FeedbackStatus.PENDING, 'feedback_type': enums.FeedbackType.SELF},
        ]
    )
    configs = await core_service.read_one(Collections.APP_CONFIGS, {'key': 'MAXIMUM_DURATIONS', 'is_deleted': False}, options={'flextern_feedback.max_days': 1})
    max_days = configs.get('flextern_feedback', {}).get('max_days', 5)  # Default to 5 if not found
    days_ms = max_days * TOTAL_MILLISECONDS_IN_A_DAY  # Convert days to milliseconds
    current_time_ms = date_utils.get_current_timestamp()

    aggregate_query.extend(
        [
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_TEAM_INFO,
                    'let': {'id': '$_id', 'user_id': token['user_id']},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$project_id', '$$id']}, {'$in': ['$$user_id', '$members.user_id']}]}}}, {'$project': {'members': 1}}],
                    'as': 'team_info',
                }
            },
            {'$unwind': {'path': '$team_info', 'preserveNullAndEmptyArrays': False}},
            {
                '$addFields': {
                    'default_feedback': {
                        '$cond': {'if': {'$gt': [{'$size': '$team_info.members'}, 1]}, 'then': default_feedback_result, 'else': [{'feedback_status': 'PENDING', 'feedback_type': 'SELF'}]}
                    }
                }
            },
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_MILESTONES,
                    'let': {'project_id': '$_id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$eq': ['$project_id', '$$project_id']}}},
                        {'$sort': {'seq': 1}},
                        {'$addFields': {'worker_match': {'$filter': {'input': '$workers', 'as': 'worker', 'cond': {'$eq': ['$$worker.user_id', token['user_id']]}}}}},
                        {'$addFields': {'milestone_submitted_at': {'$let': {'vars': {'matched_worker': {'$arrayElemAt': ['$worker_match', 0]}}, 'in': '$$matched_worker.submitted_at'}}}},
                        {
                            '$addFields': {
                                'status': {
                                    '$cond': {
                                        'if': {'$and': [{'$eq': ['$status', enums.MilestoneStatus.IN_PROGRESS]}, {'$eq': [{'$arrayElemAt': ['$worker_match.marked_complete', 0]}, True]}]},
                                        'then': enums.MilestoneStatus.IN_REVIEW,
                                        'else': '$status',
                                    }
                                }
                            }
                        },
                    ],
                    'as': 'milestone',
                }
            },
            {'$unwind': {'path': '$milestone', 'preserveNullAndEmptyArrays': False}},
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_MILESTONE_FEEDBACK,
                    'let': {'milestone_id': '$milestone._id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$and': [{'$eq': ['$milestone_id', '$$milestone_id']}, {'$eq': ['$entity.id', token['user_id']]}, {'$eq': ['$entity.type', token['user_type']]}]}}}
                    ],
                    'as': 'milestone_feedback_details',
                }
            },
            {
                '$addFields': {
                    'milestone_feedback_details': {
                        '$map': {
                            'input': '$default_feedback',
                            'as': 'default_feedback',
                            'in': {
                                '$let': {
                                    'vars': {
                                        'matching_feedback': {
                                            '$filter': {'input': '$milestone_feedback_details', 'as': 'feedback', 'cond': {'$eq': ['$$feedback.feedback_type', '$$default_feedback.feedback_type']}}
                                        }
                                    },
                                    'in': {
                                        '$mergeObjects': [
                                            '$$default_feedback',
                                            {'$cond': {'if': {'$gt': [{'$size': '$$matching_feedback'}, 0]}, 'then': {'$arrayElemAt': ['$$matching_feedback', 0]}, 'else': {}}},
                                        ]
                                    },
                                }
                            },
                        }
                    }
                }
            },
            {
                '$addFields': {
                    'is_blocked': {
                        '$and': [
                            {'$gt': ['$milestone.milestone_submitted_at', 0]},
                            {'$in': [enums.FeedbackStatus.PENDING, '$milestone_feedback_details.feedback_status']},
                            {'$gte': [current_time_ms, {'$add': ['$milestone.milestone_submitted_at', days_ms]}]},
                        ]
                    }
                }
            },
            {'$match': {'is_blocked': True}},
            {'$addFields': {'status': enums.ProjectLevel1Status.BLOCKED.value}},
            {
                '$group': {
                    '_id': '$_id',
                    'status': {'$first': '$status'},
                    'details': {'$first': '$details'},
                    'client_user_id': {'$first': '$client_user_id'},
                    'org_slug_id': {'$first': '$org_slug_id'},
                    'roles': {'$first': '$roles'},
                    'listing_details': {'$first': '$listing_details'},
                    'is_blocked': {'$first': '$is_blocked'},
                    'posted_at': {'$first': '$posted_at'},
                    'created_at': {'$first': '$created_at'},
                    'updated_at': {'$first': '$updated_at'},
                }
            },
        ]
    )
    return aggregate_query


async def aggregate_query_for_client_blocked_projects(token: dict[str, Any], client_delegate_user_ids: list[str]) -> list[dict[str, Any]]:
    aggregate_query: list[dict[str, Any]] = []
    aggregate_query.extend(aggregate_query_for_client_ongoing_projects())
    default_feedback_result = []
    default_feedback_result.extend(
        [
            {'feedback_status': enums.FeedbackStatus.PENDING, 'feedback_type': enums.FeedbackType.MANAGER_TO_PEER},
            {'feedback_status': enums.FeedbackStatus.PENDING, 'feedback_type': enums.FeedbackType.MANAGER_TO_TEAM},
        ]
    )
    configs = await core_service.read_one(Collections.APP_CONFIGS, {'key': 'MAXIMUM_DURATIONS', 'is_deleted': False}, options={'flextern_feedback.max_days': 1})
    max_days = configs.get('flextern_feedback', {}).get('max_days', 5)  # Default to 5 if not found
    days_ms = max_days * TOTAL_MILLISECONDS_IN_A_DAY  # Convert days to milliseconds
    current_time_ms = date_utils.get_current_timestamp()
    aggregate_query.extend(
        [
            {'$lookup': {'from': Collections.FLEXTERN_MILESTONES, 'localField': '_id', 'foreignField': 'project_id', 'as': 'milestone'}},
            {'$unwind': {'path': '$milestone', 'preserveNullAndEmptyArrays': False}},
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_MILESTONE_FEEDBACK,
                    'let': {'milestone_id': '$milestone._id'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {'$and': [{'$eq': ['$milestone_id', '$$milestone_id']}, {'$in': ['$entity.id', client_delegate_user_ids]}, {'$eq': ['$entity.type', token['user_type']]}]}
                            }
                        }
                    ],
                    'as': 'milestone_feedback_details',
                }
            },
            {
                '$addFields': {
                    'milestone_feedback_details': {
                        '$map': {
                            'input': default_feedback_result,
                            'as': 'default_feedback',
                            'in': {
                                '$let': {
                                    'vars': {
                                        'matching_feedback': {
                                            '$filter': {'input': '$milestone_feedback_details', 'as': 'feedback', 'cond': {'$eq': ['$$feedback.feedback_type', '$$default_feedback.feedback_type']}}
                                        }
                                    },
                                    'in': {
                                        '$mergeObjects': [
                                            '$$default_feedback',
                                            {'$cond': {'if': {'$gt': [{'$size': '$$matching_feedback'}, 0]}, 'then': {'$arrayElemAt': ['$$matching_feedback', 0]}, 'else': {}}},
                                        ]
                                    },
                                }
                            },
                        }
                    }
                }
            },
            {
                '$addFields': {
                    'is_blocked': {
                        '$and': [
                            {'$gt': ['$milestone.milestone_accepted_at', 0]},
                            {'$in': [enums.FeedbackStatus.PENDING, '$milestone_feedback_details.feedback_status']},
                            {'$gte': [current_time_ms, {'$add': ['$milestone.milestone_accepted_at', days_ms]}]},
                        ]
                    }
                }
            },
            {'$match': {'is_blocked': True}},
            {'$addFields': {'status': enums.ProjectLevel1Status.BLOCKED.value}},
            {
                '$group': {
                    '_id': '$_id',
                    'status': {'$first': '$status'},
                    'details': {'$first': '$details'},
                    'client_user_id': {'$first': '$client_user_id'},
                    'org_slug_id': {'$first': '$org_slug_id'},
                    'roles': {'$first': '$roles'},
                    'listing_details': {'$first': '$listing_details'},
                    'is_blocked': {'$first': '$is_blocked'},
                    'posted_at': {'$first': '$posted_at'},
                    'created_at': {'$first': '$created_at'},
                    'updated_at': {'$first': '$updated_at'},
                }
            },
        ]
    )
    return aggregate_query
