from typing import Any

from app.server.static import enums
from app.server.static.collections import Collections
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
