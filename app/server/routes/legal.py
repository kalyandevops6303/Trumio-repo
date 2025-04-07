from typing import Any

from fastapi import APIRouter, Depends

from app.response_schemas import legal_response
from app.server.models.legal import DocumentSignRequest
from app.server.services import legal
from app.server.static import enums
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.put('/document/sign', summary='Signs a document', responses=legal_response.json_response_schemas['document_sign_response_schema.json'])
async def sign_document(sign_request: DocumentSignRequest, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:
    """
    Signs a document of a given doc_type and doc_id.

    Args:
        sign_request (DocumentSignRequest): The request object containing the document type and ID.
        _token (Depends(JWTAuthUser([Role.TALENT, Role.CLIENT, Role.SUPER_ADMIN]]))): The user token.

    Returns:
        dict[str, Any]: The status and message of sign status.
    """
    await legal.sign_document(sign_request, _token['user_id'], _token['user_type'])
    return {'status': 'SUCCESS', 'message': 'Document signed successfully'}


@router.get('/document/info', summary='Get document info', responses=legal_response.json_response_schemas['document_info_response_schema.json'])
async def get_document_info(doc_type: enums.DocumentType, _token=Depends(JWTAuthUser([Role.TALENT, Role.CLIENT]))) -> dict[str, Any]:
    """
    Get the document info for a given doc_type.
    """
    data = await legal.get_document_info(doc_type, _token['user_type'])
    return {'status': 'SUCCESS', 'data': data}
