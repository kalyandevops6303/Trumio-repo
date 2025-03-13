from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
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


async def get_document_info(doc_type: enums.DocumentType, user_type: enums.Role) -> dict[str, Any]:
    """
    Get the document info for a given doc_type

    Args:
        doc_type (enums.DocumentType): The type of the document.

    Returns:
        dict[str, Any]: Dictionary containing the document content, id and type.
    """
    existing_documents = await core_service.read_many(Collections.DOCUMENTS, data_filter={'doc_type': doc_type, 'entity': user_type}, sort={'created_at': -1})

    if not existing_documents:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='No document found for given doc_type')

    return {'doc_content': existing_documents[0]['doc_content'], 'doc_id': existing_documents[0]['_id'], 'doc_type': existing_documents[0]['doc_type']}
