from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.server.services import legal
from app.server.static import enums
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


# Endpoint for accepting specific legal docs for a existing user
@router.put('/user/accept', summary='Accept legal document for existing user')
async def accept_document_existing_user(doc_type: enums.DocumentType, _token: dict[str, Any] = Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:
    """
    Allows an existing user (using a regular BEARER token) to accept
    a legal document such as Terms & Conditions or Privacy Policy.

    This is useful for:
    - Users who skipped document acceptance during sign-up
    - Accepting new documents added after sign-up
    - Re-accepting updated versions of documents

    Returns:
        dict[str, Any]: Success status and message
    """
    await legal.accept_document(doc_type, _token['user_id'], _token['user_type'])
    return {'status': 'SUCCESS', 'message': f'{doc_type.value} accepted successfully'}


# Endpoint for accepting specific legal docs during sign-up
@router.put('/accept', summary='Accept Terms & Conditions or Privacy Policy (Sign-up Flow)')
async def accept_document_endpoint(
    doc_type: enums.DocumentType, _token: dict[str, Any] = Depends(JWTAuthUser([Role.TALENT, Role.CLIENT], token_type=enums.TokenType.SIGN_UP))  # Require SIGN_UP token
) -> dict[str, Any]:
    """
    Allows a user during the sign-up flow (using a SIGN_UP token)
    to accept either the Terms & Conditions or the Privacy Policy.
    """
    # Validate that only the specific types can be accepted via this endpoint
    if doc_type not in [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid document type for acceptance.')

    await legal.accept_document(doc_type, _token['user_id'], _token['user_type'])
    return {'status': 'SUCCESS', 'message': f'{doc_type.value} accepted successfully'}


# Endpoint for checking acceptance status and getting document info
@router.get('/documents', summary='Get document info or check acceptance status')
async def get_documents_endpoint(doc_type: enums.DocumentType = None, doc_content_required: bool = False, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:
    """
    Combined endpoint that can:
    1. Get acceptance status for all documents (when doc_type is None)
    2. Get specific document info (when doc_type is provided)

    Parameters:
    - doc_type: Type of document (TERMS_AND_CONDITIONS or PRIVACY_POLICY), optional
    - doc_content_required: Set to true to include document content in the response
    """
    # Validate doc_type if provided
    if doc_type is not None and doc_type not in [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid document type requested. Only TERMS_AND_CONDITIONS or PRIVACY_POLICY allowed here.')

    data = await legal.get_document_data(
        user_id=_token['user_id'], user_type=_token['user_type'], doc_type=doc_type, doc_stage=enums.DocumentStage.ONBOARDING, doc_content_required=doc_content_required
    )

    return {'status': 'SUCCESS', 'data': data}


@router.get('/signup/documents', summary='Get document info or check acceptance status - Sign-Up Flow')
async def get_signup_documents_endpoint(
    doc_type: enums.DocumentType = None, doc_content_required: bool = False, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT], token_type=enums.TokenType.SIGN_UP))
) -> dict[str, Any]:
    """
    Combined endpoint that can:
    1. Get acceptance status for all documents (when doc_type is None)
    2. Get specific document info (when doc_type is provided)

    For use during sign-up process with SIGN_UP token.

    Parameters:
    - doc_type: Type of document (TERMS_AND_CONDITIONS or PRIVACY_POLICY), optional
    - doc_content_required: Set to true to include document content in the response
    """
    # Validate doc_type if provided
    if doc_type is not None and doc_type not in [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid document type requested. Only TERMS_AND_CONDITIONS or PRIVACY_POLICY allowed here.')

    data = await legal.get_document_data(
        user_id=_token['user_id'], user_type=_token['user_type'], doc_type=doc_type, doc_stage=enums.DocumentStage.ONBOARDING, doc_content_required=doc_content_required
    )

    return {'status': 'SUCCESS', 'data': data}
