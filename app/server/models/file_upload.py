from typing import Any, Optional

from pydantic import Field

from app.server.models.generic import BaseModel
from app.server.utils.schema_util import ObjectId


class Document(BaseModel):
    file_name: str = Field(..., description='Name of the document with extension', examples=['Document.pdf'])
    file_key: str = Field(..., description='Key from the pre-signed URL where the document is uploaded', examples=['projects/6710beb143ecdeaeffde0616/b0f6908c-2140-4857-891a-67bb48839c0e.pdf'])
    download_url: Optional[str] = Field(default='', description='Download URL of the document. (Not required)')
    # Calculating in the backend.
    size: int = Field(default=0, description='Size of the document in bytes', examples=[1024])
    created_at: int = Field(default=0, description='Creation time of the document in epoch time (milliseconds)', examples=[1728374885597])


class ProcessBulkUploadRequest(BaseModel):
    file_key: str


class OrganizationBulkInvitationsFileKeys(BaseModel):
    user_file_key: str = Field(..., description='File key of the user file')
    error_file_key: Optional[str] = Field(default=None, description='File key of the error file')
    user_id: ObjectId = Field(..., description='User id of the user')
    invalid_rows: Optional[list[dict[str, Any]]] = Field(default=None, description='Invalid rows from the user file')
    valid_rows: list[dict[str, Any]] = Field(..., description='Valid rows from the user file')


class OrganizationBulkInvitationsInvalidRowsFileKeysPaginatedRequest(BaseModel):
    bulk_file_key: str = Field(..., description='Bulk file key')


class OrganizationBulkInvitationsValidRowsFileKeysPaginatedRequest(BaseModel):
    bulk_file_key: str = Field(..., description='Bulk file key')
