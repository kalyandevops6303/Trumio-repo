from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.logger.custom_logger import logger
from app.server.models.legal import DocumentSignRequest, SignedBy, UserDocumentSignatureCreateDB
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.utils.date_utils import get_current_timestamp


async def sign_document(sign_request: DocumentSignRequest, user_id: str, user_type: enums.Role):
    """
    Signs a document of a given doc_type and doc_id.

    Args:
        sign_request (DocumentSignRequest): The request object containing the document type and ID.
        user_id (str): The ID of the user.
        user_type (str): The type of the user.

    """

    existing_document = await core_service.read_one(Collections.DOCUMENTS, data_filter={'_id': sign_request.doc_id, 'doc_type': sign_request.doc_type})
    if not existing_document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Document with given doc_id and doc_type not found')

    existing_signature = await core_service.read_one(
        Collections.USER_DOCUMENT_SIGNATURES, data_filter={'signed_by.user_id': user_id, 'signed_by.user_type': user_type, 'doc_id': sign_request.doc_id, 'doc_type': sign_request.doc_type}
    )
    if existing_signature:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Document already signed with given doc_id and doc_type')

    signed_by = SignedBy(user_id=user_id, user_type=user_type)
    user_document_signature = UserDocumentSignatureCreateDB(signed_by=signed_by, doc_id=sign_request.doc_id, doc_type=sign_request.doc_type, signed_at=get_current_timestamp())
    await core_service.create_one(Collections.USER_DOCUMENT_SIGNATURES, user_document_signature.model_dump())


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
        return  # Treat as success (idempotent)

    # Create the signature record
    signed_by = SignedBy(user_id=user_id, user_type=user_type)
    user_document_signature = UserDocumentSignatureCreateDB(signed_by=signed_by, doc_id=target_doc_id, doc_type=doc_type, signed_at=get_current_timestamp())
    await core_service.create_one(Collections.USER_DOCUMENT_SIGNATURES, user_document_signature.model_dump())
    logger.info(f'User {user_id} accepted {doc_type.value} (doc_id: {target_doc_id})')


async def get_document_data(
    user_type: enums.Role, doc_type: enums.DocumentType = None, user_id: str = None, doc_content_required: bool = False, doc_stage: enums.DocumentStage = enums.DocumentStage.ONBOARDING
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
        Document information or acceptance status based on provided parameters
    """
    # Build the match filter
    match_filter = {'doc_stage': doc_stage, 'entity': user_type}
    if doc_type:
        match_filter['doc_type'] = doc_type

    # Build the aggregate query
    aggregate_query: list[dict[str, Any]] = [{'$match': match_filter}, {'$group': {'_id': '$doc_type', 'latest_doc': {'$top': {'output': '$$ROOT', 'sortBy': {'created_at': -1}}}}}]

    # Add user signature lookup if user_id is provided
    if user_id:
        aggregate_query.append(
            {
                '$lookup': {
                    'from': Collections.USER_DOCUMENT_SIGNATURES,
                    'let': {'user_id': user_id, 'document_id': '$latest_doc._id', 'doc_type': '$_id'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$and': [
                                        {'$eq': ['$signed_by.user_id', '$$user_id']},
                                        {'$eq': ['$signed_by.user_type', user_type]},
                                        {'$eq': ['$doc_id', '$$document_id']},
                                        {'$eq': ['$doc_type', '$$doc_type']},
                                    ]
                                }
                            }
                        }
                    ],
                    'as': 'user_signatures',
                }
            }
        )

        # Add a field to indicate if the document is accepted
        aggregate_query.append({'$addFields': {'accepted': {'$cond': [{'$gt': [{'$size': '$user_signatures'}, 0]}, True, False]}}})

    # Create the project stage based on requirements
    project_stage = {'doc_type': '$_id', 'doc_id': '$latest_doc._id', 'doc_title': {'$ifNull': ['$latest_doc.doc_title', '']}, 'doc_stage': '$latest_doc.doc_stage'}

    if doc_content_required:
        project_stage['doc_content'] = '$latest_doc.doc_content'

    if user_id:
        project_stage['accepted'] = 1

    aggregate_query.append({'$project': project_stage})

    # Execute the query
    results = await core_service.query_read(Collections.DOCUMENTS, aggregate_query)

    # Case 1: Check acceptance status (when user_id is provided but not doc_type)
    if user_id and not doc_type:
        # Format the results as acceptance status
        acceptance_status = {}

        # Process results
        for doc in results:
            doc_type_value = doc.get('doc_type')
            if doc_type_value:
                acceptance_status[doc_type_value] = doc.get('accepted', False)

        # Ensure T&C and PP are always included with default values
        if enums.DocumentType.TERMS_AND_CONDITIONS.value not in acceptance_status:
            acceptance_status[enums.DocumentType.TERMS_AND_CONDITIONS.value] = False

        if enums.DocumentType.PRIVACY_POLICY.value not in acceptance_status:
            acceptance_status[enums.DocumentType.PRIVACY_POLICY.value] = False

        return acceptance_status

    # Case 2: Get document info (when doc_type is provided)
    if doc_type:
        if not results:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'No active document found for {doc_type.value} in stage {doc_stage.value}')

        # Return the first document (should be only one since we filtered by doc_type)
        return results[0]

    # If we reach here, neither condition was met
    raise ValueError('Either user_id or doc_type must be provided')


# async def get_acceptance_status(user_id: str, user_type: enums.Role) -> dict[str, bool]:
#     """
#     Checks if the user has accepted the T&C and Privacy Policy.
#     Assumes only one relevant document exists per type/entity.
#     """
#     required_docs = [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]
#     acceptance_status = {
#         enums.DocumentType.TERMS_AND_CONDITIONS.value: False,
#         enums.DocumentType.PRIVACY_POLICY.value: False
#     }

#     for doc_type in required_docs:
#         # Find the specific document for this type and user role
#         target_document = await core_service.read_one(
#             Collections.DOCUMENTS,
#             data_filter={'doc_type': doc_type, 'entity': user_type},
#         )

#         if target_document:
#             target_doc_id = target_document['_id']
#             # Check if a signature exists for this specific document ID
#             signature = await core_service.read_one(
#                 Collections.USER_DOCUMENT_SIGNATURES,
#                 data_filter={
#                     'signed_by.user_id': user_id,
#                     'signed_by.user_type': user_type,
#                     'doc_id': target_doc_id,
#                     'doc_type': doc_type
#                 }
#             )
#             if signature:
#                 acceptance_status[doc_type.value] = True

#     return acceptance_status

# async def get_document_info(doc_type: enums.DocumentType, user_type: enums.Role, doc_content_req: bool = False) -> dict[str, Any]:
#     """
#     Get the document info for a given doc_type.
#     Assumes only one relevant document exists per type/entity.
#     """
#     # Find the specific document based on type and entity
#     existing_document = await core_service.read_one(
#         Collections.DOCUMENTS,
#         data_filter={'doc_type': doc_type, 'entity': user_type},
#     )

#     if not existing_document:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'No active document found for {doc_type.value}')

#     if doc_content_req:
#         return {
#             'doc_content': existing_document['doc_content'],
#             'doc_id': existing_document['_id'],
#             'doc_type': existing_document['doc_type'],
#             'doc_title': existing_document.get('doc_title', "")
#         }

#     else:
#         return {
#             'doc_id': existing_document['_id'],
#             'doc_type': existing_document['doc_type'],
#             'doc_title': existing_document.get('doc_title', "")
#         }


# async def get_document_info(doc_type: enums.DocumentType, user_type: enums.Role) -> dict[str, Any]:
#     """
#     Get the document info for a given doc_type

#     Args:
#         doc_type (enums.DocumentType): The type of the document.

#     Returns:
#         dict[str, Any]: Dictionary containing the document content, id and type.
#     """
#     existing_documents = await core_service.read_many(Collections.DOCUMENTS, data_filter={'doc_type': doc_type, 'entity': user_type}, sort={'created_at': -1})

#     if not existing_documents:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='No document found for given doc_type')

#     return {'doc_content': existing_documents[0]['doc_content'], 'doc_id': existing_documents[0]['_id'], 'doc_type': existing_documents[0]['doc_type']}
