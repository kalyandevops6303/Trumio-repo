from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.static import enums
from app.server.static.enums import DocumentType
from app.server.utils.schema_util import ObjectId


class DocumentSignRequest(BaseModel):
    doc_id: ObjectId = Field(..., description='Document ID', examples=['674c8739123418d7c834bf02'])
    doc_type: DocumentType = Field(..., description='Document type', examples=['TALENT_PROFILE'])


class SignedBy(BaseModel):
    user_id: ObjectId
    user_type: enums.Role


class UserDocumentSignatureCreateDB(BaseModel):
    signed_by: SignedBy
    doc_id: ObjectId
    doc_type: DocumentType
    signed_at: int = 0
