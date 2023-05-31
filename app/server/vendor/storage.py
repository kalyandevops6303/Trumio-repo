import re
from datetime import datetime, timedelta, timezone

from azure.storage.blob import BlobClient, BlobSasPermissions, ContentSettings, generate_blob_sas
from fastapi import UploadFile

from app.server.config import config
from app.server.utils import file_utils
from app.server.vendor.client import blob_service_client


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
    return generate_blob_sas(
        account_name=blob_service_client.account_name,
        container_name=container_name,
        blob_name=blob_name,
        account_key=blob_service_client.credential.account_key,
        permission=sas_permissions,
        expiry=sas_expiry,
    )


async def get_presigned_download_url(file_key: str, expires_delta: timedelta = timedelta(minutes=5)) -> str:
    """
    This async function takes a file key and an optional timedelta object that represents
    the time delta for the pre-signed URL to expire.

    It returns a pre-signed URL string that can be used to download the file associated
    with the given file key. The function first gets a reference to the blob by using the
    given file key and container name. Then, it calls another async function to get a
    shared access signature (SAS) token with the specified permissions and expiry time.
    Finally, it constructs the pre-signed URL by appending the SAS token to the blob URL
    and returns it.

    Args:
        file_path: A string representing the key or URL of the file to be downloaded.
        expires_delta: An optional timedelta object representing the expiry time for
            the pre-signed URL. Default is 5 minutes.

    Returns:
        A string representing the pre-signed URL that can be used to download the file.
    """
    if is_url(file_key):
        file_key = BlobClient.from_blob_url(file_key).blob_name
    blob_client = blob_service_client.get_blob_client(container=config.AZURE_BLOB_CONTAINER_NAME, blob=file_key)
    sas_token = await _blob_sas(config.AZURE_BLOB_CONTAINER_NAME, blob_name=file_key, expires_delta=expires_delta, read=True)
    return f'{blob_client.url}?{sas_token}'


async def _upload_file_to_blob_storage(container_name: str, file_bytes: bytes, blob_name: str, content_type: str) -> str:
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
    # Get a reference to the container
    container_client = blob_service_client.get_container_client(container_name)

    # Upload the file to the blob storage
    upload_res = container_client.upload_blob(name=blob_name, data=file_bytes, content_settings=ContentSettings(content_type=content_type), overwrite=True)

    # Return the blob URL
    return upload_res.url


async def upload_file(folder: str, file: UploadFile) -> str:
    """
    Asynchronously uploads a file and returns the path of the uploaded file in blob storage.
    Args:
        folder (str): The folder in which the file will be stored.
        file (UploadFile): The file to be uploaded.
    Returns:
        str: The path of the uploaded file in blob storage.
    """
    file_path = file_utils.get_temp_file_path(folder=folder, filename=file.filename)
    return await _upload_file_to_blob_storage(container_name=config.AZURE_BLOB_CONTAINER_NAME, file_bytes=file.file.read(), blob_name=file_path, content_type=file.content_type)


async def generate_presigned_upload_url(file_key: str, expires_delta: timedelta = timedelta(minutes=10)) -> str:
    """
    Generates a pre-signed URL that can be used to upload a blob to Azure Blob Storage. The URL includes a time-limited
    Shared Access Signature (SAS) token that grants write permissions to the blob. The generated SAS token expires
    after the number of minutes specified by the `expires_delta` parameter.

    Args:
        file_key (str): The name of the blob to upload.
        expires_delta (timedelta, optional): The time delta for which the SAS token will be valid. Defaults to 10
            minutes.

    Returns:
        str: A URL with a time-limited SAS token for uploading the blob.
    """
    # Set the desired expiry time for the SAS token
    sas_permissions = BlobSasPermissions(write=True)  # Adjust permissions as needed
    sas_expiry = datetime.now(timezone.utc) + expires_delta
    blob_client = blob_service_client.get_blob_client(container=config.AZURE_BLOB_CONTAINER_NAME, blob=file_key)

    # Generate the SAS token for the blob
    sas_token = generate_blob_sas(
        account_name=blob_service_client.account_name,
        container_name=config.AZURE_BLOB_CONTAINER_NAME,
        blob_name=file_key,
        account_key=blob_service_client.credential.account_key,
        permission=sas_permissions,
        expiry=sas_expiry,
    )

    return f'{blob_client.url}?{sas_token}'
