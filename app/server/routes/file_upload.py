from typing import Any

from fastapi import APIRouter, Depends, Request

from app.response_schemas import file_upload_response
from app.server.config import config
from app.server.models.file_upload import OrganizationBulkInvitationsInvalidRowsFileKeysPaginatedRequest, OrganizationBulkInvitationsValidRowsFileKeysPaginatedRequest, ProcessBulkUploadRequest
from app.server.services import file_upload
from app.server.static import enums
from app.server.utils.rate_limiting_util import RateLimiting
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/user/profile/image-url', summary='Get profile image upload url', responses=file_upload_response.json_response_schemas['profile_image-url-response_schema.json'])
async def get_profile_upload_url(filename: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Get profile image upload url.

    Args:
        filename (str): The name of the image file.
        _token (Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]])): The JWT token for authentication.

    Returns:
        dict[str, Any]: A dictionary containing the response data and status.

    """
    data = await file_upload.get_profile_upload_url(filename, _token)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/talent/resume')
async def get_talent_resume_handler(filename: str, request: Request, token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Accepts Talent token.

    ### Args:
    - **filename**: The name of the file to upload.
    - **token**: The token used for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the data and status of the upload.
    """
    rate_limiting = RateLimiting(user_id=token['user_id'], request=request)
    await rate_limiting.verify_resume_rate_limit()
    data = await file_upload.get_file_upload_url(filename, 'resumes', token['user_id'], True, 5)

    return {'status': 'SUCCESS', 'data': data}


@router.delete('/talent/resume', summary='Remove talent resume', responses=file_upload_response.json_response_schemas['talent_resume_delete_response_schema.json'])
async def remove_talent_resume_handler(token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Accepts Talent token. Removes the talent's resume from profile and cleans up from the blob storage.

    ### Args:
    - **token**: The token used for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status of the removal.
    """

    data = await file_upload.remove_talent_resume(token['user_id'], is_private=True)

    return {'status': 'SUCCESS', 'data': data}


@router.get(
    '/invitation/organisation/bulk-upload/sample-csv',
    summary='Get sample csv file for bulk upload',
    responses=file_upload_response.json_response_schemas['get_bulk_upload_sample_csv_response_schema.json'],
)
async def get_bulk_upload_sample_csv(is_talent_upload: bool = False, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get sample csv file for bulk upload.
    Accepts Client token.

    ### Args:
    - **is_talent_upload**: Whether the upload is for talents or not.
    - **token**: The token used for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the download url of the sample csv file.
    """
    data = await file_upload.get_bulk_upload_sample_csv(is_talent_upload, token)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/invitation/organisation/bulk-upload')
async def get_bulk_upload_url(filename: str, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get upload url for uploading organisation csv file.
    Accepts Client token.

    ### Args:
    - **filename**: The filename of the file
    - **token**: The token used for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status of the bulk upload.
    """
    data = await file_upload.get_bulk_upload_url(filename, 'invitation_organisation_bulk_upload', token['user_id'], True, 5)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/invitation/organisation/bulk-upload/validation', responses=file_upload_response.json_response_schemas['get_bulk_upload_validation_response_schema.json'])
async def get_bulk_upload_validation(bulk_upload_request: ProcessBulkUploadRequest, is_talent_upload: bool = False, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Validate the csv file uploaded returns valid rows and download url for the invalid rows with reason column
    Accepts Client token.

    ### Args:
    - **token**: The token used for authentication.
    - **is_talent_upload**: Whether the upload is for talents or not.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status of the bulk upload.
    """
    data = await file_upload.get_bulk_upload_validation(bulk_upload_request.file_key, is_talent_upload, token)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/invitation/organisation/bulk-upload/invalid-rows/paginated', responses=file_upload_response.json_response_schemas['get_bulk_upload_file_invalid_rows_paginated_response_schema.json'])
async def get_bulk_upload_file_invalid_rows_paginated(
    request: OrganizationBulkInvitationsInvalidRowsFileKeysPaginatedRequest, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))
) -> dict[str, Any]:
    """
    Get the bulk upload file.
    Accepts Client token.

    ### Args:
    - **request**: The request object containing the bulk file key.
    - **page**: The page number.
    - **page_size**: The page size.
    - **token**: The token used for authentication.
    """
    data = await file_upload.get_bulk_upload_file_invalid_rows_paginated(request.bulk_file_key, page, page_size, token)
    return {'status': 'SUCCESS', 'data': data}


@router.post('/invitation/organisation/bulk-upload/valid-rows/paginated', responses=file_upload_response.json_response_schemas['get_bulk_upload_file_valid_rows_paginated_response_schema.json'])
async def get_bulk_upload_file_valid_rows_paginated(
    request: OrganizationBulkInvitationsValidRowsFileKeysPaginatedRequest, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))
) -> dict[str, Any]:
    """
    Get the bulk upload file.
    Accepts Client token.

    ### Args:
    - **request**: The request object containing the bulk file key.
    - **page**: The page number.
    - **page_size**: The page size.
    - **token**: The token used for authentication.
    """
    data = await file_upload.get_bulk_upload_file_valid_rows_paginated(request.bulk_file_key, page, page_size, token)
    return {'status': 'SUCCESS', 'data': data}


@router.get(
    '/flextern/identity/verification',
    summary='Get flextern identity verification document',
    responses=file_upload_response.json_response_schemas['flextern_identity_verification_response_schema.json'],
    deprecated=True,
)
async def get_flextern_resume_handler(filename: str, token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Accepts Flextern Talent token.

    ### Args:
    - **filename**: The name of the file to upload.
    - **token**: The token used for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the data and status of the upload.
    """

    data = await file_upload.get_flextern_file_upload_url(filename, 'resumes', token['user_id'], True, 5)

    return {'status': 'SUCCESS', 'data': data}


@router.delete(
    '/flextern/identity/verification',
    summary='Removes flextern identity verification document',
    responses=file_upload_response.json_response_schemas['flextern_identity_verification_delete_response_schema.json'],
    deprecated=True,
)
async def remove_flextern_resume_handler(token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Accepts Talent token. Removes the talent's resume from profile and cleans up from the blob storage.

    ### Args:
    - **token**: The token used for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the status of the removal.
    """

    data = await file_upload.remove_flextern_identity_verification(token['user_id'], is_private=True)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/team/team-logo-url', summary='Get team logo image upload url', deprecated=True)
async def get_team_logo_upload_url(filename: str, _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Get team logo image upload url.

    Args:
        filename (str): The name of the file to upload.
        _token (Depends): The JWT token for authorization.

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the upload.
    """
    data = await file_upload.get_team_logo_upload_url(filename, _token)

    return {'data': data, 'status': 'SUCCESS'}


@router.get('/storage/sas-token', summary='Get SAS token for public blob container', responses=file_upload_response.json_response_schemas['sas_token_response_schema.json'])
async def get_sas_token_for_public_blob_container(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    """
    Get SAS token for public blob container.
    """
    data = await file_upload.get_sas_token_for_container(config.AZURE_PUBLIC_BLOB_CONTAINER_NAME)
    return {'data': data, 'status': 'SUCCESS'}
