from typing import Any, Optional


class CustomHTTPException(Exception):
    def __init__(self, status_code: int, detail: Any = None, additional_info: Optional[dict[str, Any]] = None, headers: Optional[dict[str, str]] = None):
        """
        Custom HTTPException that supports additional_info for errorData.

        Args:
            status_code (int): HTTP status code.
            detail (Any, optional): Main error message.
            additional_info (dict, optional): Additional fields for errorData.
            headers (dict, optional): Optional response headers.
        """
        self.additional_info = additional_info or {}
        self.status_code = status_code
        self.detail = detail
        self.headers = headers
