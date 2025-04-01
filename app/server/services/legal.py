from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.logger.custom_logger import logger
from app.server.models.legal import SignedBy, UserDocumentSignatureCreateDB
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.utils.date_utils import get_current_timestamp


async def accept_document(doc_type: enums.DocumentType, user_id: str, user_type: enums.Role):
    """
    Records the acceptance of a specific legal document (T&C or PP) by a user.
    Assumes only one relevant document exists per type/entity.
    Does NOT handle checkpoint updates.
    """
    if doc_type not in [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]:
        raise ValueError('Acceptance is only supported for TERMS_AND_CONDITIONS or PRIVACY_POLICY')

    target_document = await core_service.read_one(Collections.DOCUMENTS, data_filter={'doc_type': doc_type, 'entity': user_type})

    if not target_document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'Active {doc_type.value} document not found for user type {user_type.value}')

    target_doc_id = target_document['_id']

    # Check if this specific document ID has already been signed by this user
    existing_signature = await core_service.read_one(
        Collections.USER_DOCUMENT_SIGNATURES, data_filter={'signed_by.user_id': user_id, 'signed_by.user_type': user_type, 'doc_id': target_doc_id, 'doc_type': doc_type}
    )

    if existing_signature:
        logger.info(f'User {user_id} already accepted {doc_type.value} (doc_id: {target_doc_id})')
        return

    # Create the signature record
    signed_by = SignedBy(user_id=user_id, user_type=user_type)
    user_document_signature = UserDocumentSignatureCreateDB(signed_by=signed_by, doc_id=target_doc_id, doc_type=doc_type, signed_at=get_current_timestamp())
    await core_service.create_one(Collections.USER_DOCUMENT_SIGNATURES, user_document_signature.model_dump())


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

    # If doc_type is None, format the response as a dictionary mapping document types to acceptance status
    if doc_type is None:
        acceptance_status = {}
        # Initialize standard document types with default False values
        acceptance_status[enums.DocumentType.TERMS_AND_CONDITIONS.value] = False
        acceptance_status[enums.DocumentType.PRIVACY_POLICY.value] = False

        # Update with actual acceptance status from results
        for doc in results:
            doc_type_value = doc.get('doc_type')
            if doc_type_value:
                acceptance_status[doc_type_value] = doc.get('accepted', False)

        return acceptance_status

    # If doc_type is provided, return the results directly
    return results
