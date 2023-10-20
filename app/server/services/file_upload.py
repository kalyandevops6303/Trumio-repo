from datetime import timedelta
from typing import Any

from app.server.utils import file_utils
from app.server.vendor import storage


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
