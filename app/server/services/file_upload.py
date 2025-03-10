from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.models.file_upload import Document
from app.server.services import auth_manager
from app.server.static import localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, file_utils
from app.server.vendor import storage
from app.server.vendor.client import redis_client


async def get_profile_upload_url(filename: str, token: dict[str, Any]) -> dict[str, Any]:
    """
    Generate a presigned upload URL for the user's profile image.

    Args:
        filename (str): The name of the file to upload.
        token (dict[str, Any]): The user's authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the upload URL and file key.
    """
    # Extract the user ID from the token
    user_id = token['user_id']

    # Generate the file path based on the user ID and filename
    folder = f'profile/{user_id}'
    filepath = file_utils.get_temp_file_path(folder=folder, filename=filename)

    # Generate the presigned upload URL with a 2-minute expiration time
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=False, expires_delta=timedelta(minutes=2))

    # Return the upload URL and file key
    return {'upload_url': upload_url, 'file_key': filepath}


async def get_project_upload_url(filename: str, user_id: str) -> dict[str, Any]:
    """
    Generate a presigned upload URL for a project file.

    Args:
        filename (str): The name of the file.
        user_id (str): The ID of the user.

    Returns:
        dict[str, Any]: A dictionary containing the upload URL and the file key.
    """
    # Get the temporary file path for the project upload
    filepath = file_utils.get_temp_file_path(folder=f'projects/{user_id}/', filename=filename)

    # Generate a presigned upload URL for the file
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=True, expires_delta=timedelta(minutes=5))

    # Return the upload URL and the file key
    return {'upload_url': upload_url, 'file_key': filepath}


async def get_team_logo_upload_url(filename: str, token: dict[str, Any]) -> dict[str, Any]:
    """
    Generate a presigned upload URL for a team logo file.

    Args:
        filename (str): The name of the file.
        token (dict[str, Any]): The user's token.

    Returns:
        dict[str, Any]: A dictionary containing the upload URL and file key.
    """
    # Extract the user ID from the token
    user_id = token['user_id']

    # Generate the file path for the team logo
    filepath = file_utils.get_temp_file_path(folder=f'teams/{user_id}', filename=filename)

    # Generate the presigned upload URL
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=False, expires_delta=timedelta(minutes=2))

    # Return the upload URL and file key
    return {'upload_url': upload_url, 'file_key': filepath}


async def get_file_upload_url(filename: str, folder: str, unique_id: str, is_private: bool = True, expires_delta_in_min: int = 5) -> dict[str, Any]:
    """
    Generates a presigned upload URL for a file.

    Args:
        filename (str): The name of the file.
        folder (str): The folder where the file will be uploaded.
        unique_id (str): A unique identifier for the file.
        is_private (bool, optional): A flag indicating whether the uploaded file should be private. Defaults to True.
        expires_delta_in_min (int, optional): The expiration time for the presigned URL in minutes. Defaults to 5.

    Returns:
        dict[str, Any]: A dictionary containing the generated upload URL and the file key.
    """
    filepath = file_utils.get_temp_file_path(folder=f'{folder}/{unique_id}/', filename=filename)

    expires_delta = timedelta(minutes=expires_delta_in_min)
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=is_private, expires_delta=expires_delta)

    return {'upload_url': upload_url, 'file_key': filepath}


async def get_flextern_file_upload_url(filename: str, folder: str, unique_id: str, is_private: bool = True, expires_delta_in_min: int = 5) -> dict[str, Any]:
    """
    Generates a presigned upload URL for a file.

    Args:
        filename (str): The name of the file.
        folder (str): The folder where the file will be uploaded.
        unique_id (str): A unique identifier for the file.
        is_private (bool, optional): A flag indicating whether the uploaded file should be private. Defaults to True.
        expires_delta_in_min (int, optional): The expiration time for the presigned URL in minutes. Defaults to 5.

    Returns:
        dict[str, Any]: A dictionary containing the generated upload URL and the file key.
    """
    filepath = file_utils.get_temp_file_path(folder=f'{folder}/{unique_id}/', filename=filename)

    expires_delta = timedelta(minutes=expires_delta_in_min)
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=is_private, expires_delta=expires_delta)

    return {'upload_url': upload_url, 'file_key': filepath}


async def verify_project_files(documents: list[Document]) -> list[Document]:
    for document in documents:
        file_properties = await storage.verify_blob(
            document.file_key,
            [
                # 'image/jpg',
                # 'image/jpeg',
                # 'image/png',
                # 'text/*',
                'application/pdf',
                # 'application/msword',
                # 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                # 'application/epub+zip',
                'multipart/form-data',
            ],
        )
        document.size = file_properties.size
        document.created_at = date_utils.get_current_timestamp()
    return documents or []


async def remove_talent_resume(user_id: str, is_private: bool = True) -> dict[str, Any]:
    """
    Removes talent's resume from the profile and cleans it up on the blob storage.

    Args:
        - user_id: A unique identifier of the user.
        - is_private (bool, optional): A flag indicating whether the resume file is private. Defaults to True.

    Returns:
        dict[str, Any]: A dictionary containing the status message of the request.
    """

    try:
        talent_info = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id}, options={'resume': 1})
        if 'resume' not in talent_info:
            return {'message': 'Resume doesn\'t exist'}

        await core_service.update_one(Collections.TALENT_INFO, data_filter={'user_id': user_id}, update={'$unset': {'resume': ''}}, upsert=False)
        await storage.remove_file(talent_info['resume']['file_key'], is_private)

    except Exception as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error

    return {'message': 'Resume deleted successfully'}


async def remove_flextern_identity_verification(user_id: str, is_private: bool = True) -> dict[str, Any]:
    """
    Removes flextern talent's identity verification from the profile and cleans it up on the blob storage.

    Args:
        - user_id: A unique identifier of the user.
        - is_private (bool, optional): A flag indicating whether the resume file is private. Defaults to True.

    Returns:
        dict[str, Any]: A dictionary containing the status message of the request.
    """

    try:
        if await auth_manager.verify_flextern_talent_by_email(user_email=user_id):
            talent_info = await core_service.read_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id}, options={'identity_verification': 1})
            if 'identity_verification' not in talent_info:
                return {'message': 'Identity verification document doesn\'t exist'}

            await core_service.update_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id}, update={'$unset': {'identity_verification': ''}}, upsert=False)
            await storage.remove_file(talent_info['identity_verification']['file_key'], is_private)
        else:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_ADDITION_DATA_NOT_FOUND)

    except Exception as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error

    return {'message': 'Resume deleted successfully'}


async def get_sas_token_for_container(container_name: str = config.AZURE_PUBLIC_BLOB_CONTAINER_NAME, expires_delta: timedelta = timedelta(minutes=config.ACCESS_TOKEN_VALIDITY)) -> str:
    """
    Generates a SAS token for a container.

    Args:
        container_name (str): The name of the container.
        expires_delta (timedelta): The expiration time for the SAS token.

    Returns:
        str: The SAS token for the container.
    """
    storage_account_name = storage.get_storage_account_name()
    cache_key = f'{storage_account_name}:{container_name}'
    sas_token = redis_client.get(cache_key)
    if not sas_token:
        sas_token = await storage.get_container_sas_token(container_name, expires_delta)
        redis_client.set(cache_key, sas_token, ex=expires_delta - timedelta(minutes=5) if expires_delta > timedelta(minutes=5) else expires_delta)
    return sas_token
