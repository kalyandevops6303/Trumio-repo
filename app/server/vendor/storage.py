from typing import Any

from fastapi.datastructures import UploadFile


async def upload_file(_folder: str, _file: UploadFile) -> dict[str, Any]:
    """Uploads file to specific folder on Azure

    Args:
        folder (str): Directory where the file is to be written. Could be nested sub directories
        file (UploadFile): file object

    Returns:
        dict[str, Any]: response
    """
    # TODO: Implement
    return {}
