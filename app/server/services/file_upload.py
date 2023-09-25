from datetime import timedelta
from typing import Any

from app.server.utils import file_utils
from app.server.vendor import storage


async def get_profile_upload_url(filename: str, token: dict[str, Any]) -> dict[str, Any]:
    user_id = token['user_id']
    filepath = file_utils.get_temp_file_path(folder=f'profile/{user_id}', filename=filename)  # profile/{user_id}

    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=False, expires_delta=timedelta(minutes=2))

    return {'upload_url': upload_url, 'file_key': filepath}


async def get_project_upload_url(filename: str, user_id: str) -> dict[str, Any]:
    filepath = file_utils.get_temp_file_path(folder=f'projects/{user_id}/', filename=filename)  # projects/{user_id}/

    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=True, expires_delta=timedelta(minutes=5))

    return {'upload_url': upload_url, 'file_key': filepath}


async def get_team_logo_upload_url(filename: str, token: dict[str, Any]) -> dict[str, Any]:

    user_id = token['user_id']
    filepath = file_utils.get_temp_file_path(folder=f'teams/{user_id}', filename=filename)  # profile/{user_id}

    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=False, expires_delta=timedelta(minutes=2))

    return {'upload_url': upload_url, 'file_key': filepath}
