# pylint: skip-file
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse, urlunparse

from azure.storage.blob import BlobClient, BlobSasPermissions, ContainerSasPermissions, ContentSettings, generate_blob_sas, generate_container_sas
from fastapi import HTTPException, UploadFile, status

from app.server.config import config
from app.server.logger.custom_logger import logger
from app.server.static.enums import FileScanningStatus
from app.server.utils import file_utils
from app.server.vendor.client import blob_service_client

storage_logger = logger.bind(vendor='Azure-Blob-Storage')


def is_url(key: str) -> bool:
    """
    Checks if a given string is a URL.

    Args:
        string (str): The string to check.

    Returns:
        bool: True if the string is a URL, False otherwise.
    """
    url_pattern = re.compile(r'^(http|https|ftp)://')
    return bool(re.match(url_pattern, key))


async def _blob_sas(container_name: str, blob_name: str, expires_delta: timedelta = timedelta(minutes=5), **kwargs) -> str:
    """
    Generates a Shared Access Signature (SAS) token for the given blob in the specified container.

    Args:
        container_name (str): The name of the container.
        blob_name (str): The name of the blob.
        expires_delta (timedelta, optional): The time delta for which the SAS token is valid. Default is 5 minutes.
        **kwargs: Additional arguments that can be passed to BlobSasPermissions.

    Returns:
        str: The generated SAS token for the blob.
    """
    # Set the desired permissions and expiry time for the SAS token
    sas_permissions = BlobSasPermissions(kwargs)  # Adjust permissions as needed
    sas_expiry = datetime.now(timezone.utc) + expires_delta
    try:
        return generate_blob_sas(
            account_name=blob_service_client.account_name,
            container_name=container_name,
            blob_name=blob_name,
            account_key=blob_service_client.credential.account_key,
            permission=sas_permissions,
            expiry=sas_expiry,
        )
    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


async def get_container_sas_token(container_name: str, expires_delta: timedelta = timedelta(minutes=5)) -> str:
    """
    Generates a Shared Access Signature (SAS) token for the given container.

    Args:
        container_name (str): The name of the container.
        expires_delta (timedelta, optional): The time delta for which the SAS token is valid. Default is 5 minutes.

    Returns:
        str: The generated SAS token for the container.
    """
    sas_expiry = datetime.now(timezone.utc) + expires_delta
    try:
        return generate_container_sas(
            account_name=blob_service_client.account_name,
            container_name=container_name,
            account_key=blob_service_client.credential.account_key,
            permission=ContainerSasPermissions(read=True),  # only allow read permission for the container
            expiry=sas_expiry,
        )

    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


def get_storage_account_name() -> str:
    """
    Returns the name of the storage account.
    """
    return blob_service_client.account_name


async def get_presigned_download_url(file_key: str, is_private: bool = True, expires_delta: timedelta = timedelta(minutes=5), generate_sas_token: bool = True) -> str:
    """
    Return a pre-signed URL for downloading a file.

    This async function takes a file key and an optional timedelta object that represents
    the time delta for the pre-signed URL to expire.

    Args:
        file_key: A string representing the key or URL of the file to be downloaded.
        is_private: A boolean indicating whether the file is private or public. Default is True.
        expires_delta: An optional timedelta object representing the expiry time for
                       the pre-signed URL. Default is 5 minutes.

    Returns:
        A string representing the pre-signed URL that can be used to download the file.
    """
    if not file_key:
        return ''
    container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME

    try:
        # Handle file_key if it's a URL
        if is_url(file_key):
            parsed_url = urlparse(file_key)
            # Replace custom domain with Azure's primary hostname if necessary
            if parsed_url.netloc == config.REDIRECTION_BLOB_BASE_URI:
                parsed_url = parsed_url._replace(netloc=blob_service_client.primary_hostname)
                file_key = urlunparse(parsed_url)
            # Extract the blob name from the URL
            file_key = BlobClient.from_blob_url(urlunparse(parsed_url)).blob_name

        # Get the blob client for the specified container and blob key
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=file_key)

        # Determine URL based on the privacy setting
        if not (is_private or generate_sas_token):
            blob_url = blob_client.url
        else:
            # Generate SAS token for private files
            sas_token = await _blob_sas(container_name=container_name, blob_name=file_key, expires_delta=expires_delta, read=True)
            blob_url = f'{blob_client.url}?{sas_token}'

        # Replace the hostname with the custom API gateway hostname if specified
        if config.REDIRECTION_BLOB_BASE_URI:
            parsed_url = urlparse(blob_url)
            parsed_url = parsed_url._replace(netloc=config.REDIRECTION_BLOB_BASE_URI)
            blob_url = urlunparse(parsed_url)

        return blob_url
    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


async def generate_download_url(file_key: str, is_private: bool = True):
    """
    Generates a URL for a file based on its file key.

    Args:
        file_key (str): The file key.
        is_private (bool, optional): Whether the file is private or public. Defaults to True.

    Returns:
        str: The generated URL for the file.
    """
    container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME

    try:
        # Handle file_key if it's a URL
        if is_url(file_key):
            parsed_url = urlparse(file_key)
            # Check if the URL has a custom domain that needs to be replaced
            if parsed_url.netloc == config.REDIRECTION_BLOB_BASE_URI:
                # Replace custom domain with Azure's primary hostname for proper blob client initialization
                parsed_url = parsed_url._replace(netloc=blob_service_client.primary_hostname)
                file_key = urlunparse(parsed_url)
            # Extract the blob name from the URL
            file_key = BlobClient.from_blob_url(urlunparse(parsed_url)).blob_name

        # Get the blob client for the specified container and blob key
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=file_key)
        blob_url = blob_client.url

        # Optionally replace the hostname with the custom API gateway hostname if specified
        if config.REDIRECTION_BLOB_BASE_URI:
            parsed_url = urlparse(blob_url)
            parsed_url = parsed_url._replace(netloc=config.REDIRECTION_BLOB_BASE_URI)
            blob_url = urlunparse(parsed_url)

        return blob_url
    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


async def upload_file_to_blob_storage(container_name: str, file_bytes: bytes, blob_name: str, content_type: str) -> str:
    """
    Uploads a file to Blob Storage container.
    Args:
        container_name (str): The name of the container.
        file_bytes (bytes): The file bytes to upload.
        blob_name (str): The name of the blob.
        content_type (str): The content type of the blob.
    Returns:
        str: The URL of the uploaded blob.
    """
    try:
        # Get a reference to the container
        container_client = blob_service_client.get_container_client(container_name)

        # Upload the file to the blob storage
        upload_res = container_client.upload_blob(name=blob_name, data=file_bytes, content_settings=ContentSettings(content_type=content_type), overwrite=True)

        # Return the blob URL
        return upload_res.url
    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


async def upload_file(folder: str, file: UploadFile, is_private: bool = True) -> str:
    """
    Asynchronously uploads a file and returns the path of the uploaded file in blob storage.

    Args:
        folder (str): The folder in which the file will be stored.
        file (UploadFile): The file to be uploaded.
        is_private (bool): Flag indicating whether the file should be stored in a private or public blob container. Default is True.

    Returns:
        str: The path of the uploaded file in blob storage.
    """
    # Determine the container name based on the value of the is_private flag
    container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME
    try:
        # Generate the file path using the folder and filename
        file_path = file_utils.get_temp_file_path(folder=folder, filename=file.filename)

        # Upload the file to blob storage and return the path of the uploaded file
        return await upload_file_to_blob_storage(container_name=container_name, file_bytes=file.file.read(), blob_name=file_path, content_type=file.content_type)
    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


async def generate_presigned_upload_url(file_key: str, is_private: bool = True, expires_delta: timedelta = timedelta(minutes=10)) -> str:
    """
    Generates a pre-signed URL that can be used to upload a blob to Azure Blob Storage.

    Args:
        file_key (str): The name of the blob to upload.
        is_private (bool, optional): Indicates whether the blob should be uploaded to a private container. Defaults to True.
        expires_delta (timedelta, optional): The time delta for which the SAS token will be valid. Defaults to 10 minutes.

    Returns:
        str: A URL with a time-limited SAS token for uploading the blob.
    """
    try:
        # Set the desired expiry time for the SAS token
        sas_permissions = BlobSasPermissions(write=True)  # Adjust permissions as needed
        sas_expiry = datetime.now(timezone.utc) + expires_delta

        # Determine the container name based on the `is_private` flag
        container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME

        # Get the blob client for the specified container and blob key
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=file_key)

        # Generate the SAS token for the blob
        sas_token = generate_blob_sas(
            account_name=blob_service_client.account_name,
            container_name=container_name,
            blob_name=file_key,
            account_key=blob_service_client.credential.account_key,
            permission=sas_permissions,
            expiry=sas_expiry,
        )
        blob_url = blob_client.url
        if config.REDIRECTION_BLOB_BASE_URI:
            parsed_url = urlparse(blob_url)
            parsed_url = parsed_url._replace(netloc=config.REDIRECTION_BLOB_BASE_URI)
            blob_url = urlunparse(parsed_url)

        # Return the pre-signed URL with the SAS token
        return f'{blob_url}?{sas_token}'

    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


async def verify_blob(file_key: str, allowed_content_types: list[str] = None, is_private: bool = True):
    # Determine the container name based on whether the file is private or public
    container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME
    try:
        blob_client = blob_service_client.get_blob_client(container_name, file_key)
        # Get blob properties
        properties = blob_client.get_blob_properties()
        content_type = properties.content_settings.content_type
        for allowed_type in allowed_content_types:
            # Check if the allowed type contains a wildcard
            if '*' in allowed_type:
                # Use regex matching for wildcards
                pattern = '^' + allowed_type.replace('*', '.*') + '$'
                if re.match(pattern, content_type):
                    return properties
            else:
                # For exact types (like 'text/csv'), check if the content_type starts with it
                # This handles cases like 'text/csv; charset=utf-8'
                if content_type.startswith(allowed_type):
                    return properties
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    raise HTTPException(status_code=400, detail=f'Content type is not valid for file {file_key}. Allowed content types are {allowed_content_types}')


def check_file_for_threats(file_key: str, file_name: str, is_private: bool = True):
    """Checks a single file for threats based on its tags."""
    try:
        container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME
        # Get the blob client for the current blob
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=file_key)

        # Get blob tags, assuming they're available
        tags = blob_client.get_blob_tags()

        file_status = FileScanningStatus.SCANNING
        if scan_result := tags.get('Malware Scanning scan result'):
            if scan_result == 'No threats found':
                file_status = FileScanningStatus.CLEAN
            else:
                file_status = FileScanningStatus.THREAT

        return {'file_key': file_key, 'status': file_status, 'file_name': file_name}

    except Exception as error:
        storage_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error


async def remove_file(file_path: str, is_private: bool = True):
    """
    Asynchronously uploads a file and returns the path of the uploaded file in blob storage.

    Args:
        file (str): The path where the file is located.
        is_private (bool): Flag indicating whether the file should be stored in a private or public blob container. Default is True.

    Returns:
    """
    # Determine the container name based on the value of the is_private flag
    container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME
    try:
        # Get a reference to the container
        container_client = blob_service_client.get_container_client(container_name)

        # Get the BlobClient
        blob_client = container_client.get_blob_client(file_path)

        # Delete the blob
        blob_client.delete_blob()
        return file_path
    except Exception as exc:
        storage_logger.exception(exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


async def download_blob_content(file_key: str, is_private: bool = True) -> bytes:
    """
    Downloads the content of a blob.

    Args:
        file_key (str): The key of the blob to download.
        is_private (bool, optional): Whether the blob is in the private container. Defaults to True.

    Returns:
        bytes: The content of the blob.

    Raises:
        HTTPException: If the blob cannot be found or an error occurs during download.
    """
    container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME
    storage_logger.info(f"Attempting to download blob '{file_key}' from container '{container_name}'")
    try:
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=file_key)
        downloader = blob_client.download_blob()
        content = downloader.readall()
        storage_logger.info(f"Successfully downloaded blob '{file_key}' from container '{container_name}'")
        return content
    except Exception as error:  # Consider catching more specific Azure exceptions like ResourceNotFoundError
        storage_logger.exception(f"Failed to download blob '{file_key}' from container '{container_name}': {error}")
        # Map Azure specific errors to appropriate HTTP exceptions if needed
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'Could not find or access file: {file_key}') from error
