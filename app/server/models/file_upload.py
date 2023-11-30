from typing import Optional

from app.server.models.generic import BaseModel


class Document(BaseModel):
    file_name: str
    file_key: str
    download_url: Optional[str] = ''
    # Calculating in the backend.
    size: int = 0
    created_at: int = 0
