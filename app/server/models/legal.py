from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.static.enums import DocumentType


class DocumentSignRequest(BaseModel):
    doc_id: str
    doc_type: DocumentType


class SignedBy(BaseModel):
    user_id: str
    user_type: enums.Role


class UserDocumentSignatureCreateDB(BaseModel):
    signed_by: SignedBy
    doc_id: str
    doc_type: DocumentType
    signed_at: int = 0
