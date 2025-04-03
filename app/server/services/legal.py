from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.legal import SignedBy, UserDocumentSignatureCreateDB
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.utils.date_utils import get_current_timestamp


# pylint: disable=too-many-locals
async def accept_document(doc_type: Optional[enums.DocumentType], user_id: str, user_type: enums.Role):
    """
    Records the acceptance of a specific legal document (T&C or PP) by a user.
    Assumes only one relevant document exists per type/entity.
    Does NOT handle checkpoint updates.
    """
    valid_doc_types = [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]

    if doc_type and doc_type not in valid_doc_types:
        raise ValueError('Acceptance is only supported for TERMS_AND_CONDITIONS or PRIVACY_POLICY')

    doc_types_to_check = [doc_type] if doc_type else valid_doc_types

    documents_filter = {'doc_type': {'$in': doc_types_to_check}, 'entity': user_type}
    target_documents = await core_service.read_many(Collections.DOCUMENTS, data_filter=documents_filter, sort={'created_at': -1})

    if not target_documents:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Active {', '.join([d.value for d in doc_types_to_check])} document(s) not found for user type {user_type.value}")

    latest_documents = {}
    for doc in target_documents:
        if doc['doc_type'] not in latest_documents or doc['created_at'] > latest_documents[doc['doc_type']].get('created_at', 0):
            latest_documents[doc['doc_type']] = doc  # Store the most recent one

    doc_ids = [doc['_id'] for doc in latest_documents.values()]
    existing_signatures = await core_service.read_many(Collections.USER_DOCUMENT_SIGNATURES, data_filter={'signed_by.user_id': user_id, 'signed_by.user_type': user_type, 'doc_id': {'$in': doc_ids}})

    already_signed_ids = {sig['doc_id'] for sig in existing_signatures}
    docs_to_sign = [doc for doc in latest_documents.values() if doc['_id'] not in already_signed_ids]

    if not docs_to_sign:
        return 'All required documents already accepted'

    signed_by = SignedBy(user_id=user_id, user_type=user_type)
    timestamp = get_current_timestamp()

    signature_records = [UserDocumentSignatureCreateDB(signed_by=signed_by, doc_id=doc['_id'], doc_type=doc['doc_type'], signed_at=timestamp).model_dump() for doc in docs_to_sign]

    await core_service.create_many(Collections.USER_DOCUMENT_SIGNATURES, signature_records)
    return f"Successfully accepted {', '.join([doc['doc_type'] for doc in docs_to_sign])}"


async def get_document_data(
    user_id: str, user_type: enums.Role, doc_type: enums.DocumentType = None, doc_content_required: bool = False, doc_stage: enums.DocumentStage = enums.DocumentStage.ONBOARDING
) -> dict[str, Any]:
    """
    Combined function that can:
    1. Get document information for specific document types
    2. Check user's acceptance status for required documents

    Args:
        user_type: Role of the user
        doc_type: Type of document (optional)
        user_id: ID of the user (required for acceptance status)
        doc_content_required: Whether to include document content in response
        doc_stage: Stage of the document (default: ONBOARDING)

    Returns:
        If doc_type is None: Dictionary with document types as keys and acceptance status as values
        If doc_type is specified: Document information for the requested document type
    """
    # Build the match filter
    match_filter = {'doc_stage': doc_stage, 'entity': user_type}
    if doc_type:
        match_filter['doc_type'] = doc_type

    # Build the aggregate query
    aggregate_query: list[dict[str, Any]] = [{'$match': match_filter}, {'$group': {'_id': '$doc_type', 'latest_doc': {'$top': {'output': '$$ROOT', 'sortBy': {'created_at': -1}}}}}]

    # Add user signature lookup if user_id is provided
    aggregate_query.extend(
        [
            {
                '$lookup': {
                    'from': Collections.USER_DOCUMENT_SIGNATURES,
                    'let': {'user_id': user_id, 'document_id': '$latest_doc._id', 'doc_type': '$latest_doc.doc_type'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$signed_by.user_id', '$$user_id']}, {'$eq': ['$doc_id', '$$document_id']}, {'$eq': ['$doc_type', '$$doc_type']}]}}}],
                    'as': 'user_signatures',
                }
            },
            {'$unwind': {'path': '$user_signatures', 'preserveNullAndEmptyArrays': True}},
        ]
    )

    # Add a field to indicate if the document is accepted
    aggregate_query.append({'$addFields': {'signed_at': {'$ifNull': ['$user_signatures.signed_at', None]}}})

    # Add projection stage to control output fields
    project_stage = {
        '_id': 1,
        'doc_id': '$latest_doc._id',
        'doc_type': '$latest_doc.doc_type',
        'doc_title': '$latest_doc.doc_title',
        'doc_stage': '$latest_doc.doc_stage',
        'signed_at': 1,
        'accepted': {'$cond': [{'$ne': ['$signed_at', None]}, True, False]},
    }

    # Only include content if requested
    if doc_content_required:
        project_stage['doc_content'] = '$latest_doc.doc_content'

    aggregate_query.append({'$project': project_stage})

    results = await core_service.query_read(Collections.DOCUMENTS, aggregate_query)

    return results
