from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.server.services import legal
from app.server.static import enums
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


# @router.put('/document/sign', summary='Signs a document')
# async def sign_document(sign_request: DocumentSignRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:
#     """
#     Signs a document of a given doc_type and doc_id.

#     Args:
#         sign_request (DocumentSignRequest): The request object containing the document type and ID.
#         _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]]))): The user token.

#     Returns:
#         dict[str, Any]: The status and message of sign status.
#     """
#     await legal.sign_document(sign_request, _token['user_id'], _token['user_type'])
#     return {'status': 'SUCCESS', 'message': 'Document signed successfully'}


# @router.get('/document/info', summary='Get document info')
# async def get_document_info(doc_type: enums.DocumentType, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:
#     """
#     Get the document info for a given doc_type.
#     """
#     data = await legal.get_document_info(doc_type, _token['user_type'])
#     return {'status': 'SUCCESS', 'data': data}


# Endpoint for accepting specific legal docs during sign-up
@router.put('/accept/{doc_type}', summary='Accept Terms & Conditions or Privacy Policy (Sign-up Flow)')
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


# Endpoint for checking acceptance status for logged-in users
@router.get('/acceptance-status', summary='Check acceptance status for T&C & Privacy Policy')
async def get_acceptance_status_endpoint(_token: dict[str, Any] = Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:  # Default BEARER token
    """
    Checks if the currently logged-in user has accepted the
    Terms & Conditions and Privacy Policy.
    """
    status_data = await legal.get_document_data(user_id=_token['user_id'], user_type=_token['user_type'])
    return {'status': 'SUCCESS', 'data': status_data}


# Endpoint to get specific document info
@router.get('/document/info/{doc_type}', summary='Get specific legal document info (T&C or PP)')
async def get_specific_document_info(doc_type: enums.DocumentType, doc_content_required: bool = False, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:
    """
    Get the content and ID of the active Terms & Conditions or Privacy Policy
    relevant to the user's role.

    Parameters:
    - doc_type: Type of document (TERMS_AND_CONDITIONS or PRIVACY_POLICY)
    - doc_content_required: Set to true to include the document content in the response
    """
    # Allow fetching only T&C or PP via this endpoint
    if doc_type not in [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid document type requested. Only TERMS_AND_CONDITIONS or PRIVACY_POLICY allowed here.')

    data = await legal.get_document_data(doc_type=doc_type, user_type=_token['user_type'], doc_stage=enums.DocumentStage.ONBOARDING, doc_content_required=doc_content_required)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/signup/document/info/{doc_type}', summary='Get specific legal document info (T&C or PP) - Sign-Up Flow')
async def get_signup_specific_document_info(
    doc_type: enums.DocumentType, doc_content_required: bool = False, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT], token_type=enums.TokenType.SIGN_UP))  # Explicitly require SIGN_UP token
) -> dict[str, Any]:
    """
    Get the content and ID of the active Terms & Conditions or Privacy Policy
    relevant to the user's role during the sign-up process. Requires SIGN_UP token.

    Parameters:
    - doc_type: Type of document (TERMS_AND_CONDITIONS or PRIVACY_POLICY)
    - doc_content_required: Set to true to include the document content in the response
    """
    if doc_type not in [enums.DocumentType.TERMS_AND_CONDITIONS, enums.DocumentType.PRIVACY_POLICY]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid document type requested. Only TERMS_AND_CONDITIONS or PRIVACY_POLICY allowed here.')

    data = await legal.get_document_data(doc_type=doc_type, user_type=_token['user_type'], doc_stage=enums.DocumentStage.ONBOARDING, doc_content_required=doc_content_required)
    return {'status': 'SUCCESS', 'data': data}
