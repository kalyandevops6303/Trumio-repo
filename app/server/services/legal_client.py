from typing import Any

from app.server.config import config
from app.server.http_client.http_client import RequestConfig, RestClient


class LegalClient:
    def __init__(self):
        self.client = RestClient.init(base_url=config.PROJECT_SERVICE_URL)

    async def assign_workers(self, project_id: str, cookies: dict[str, Any]) -> dict[str, Any]:
        """
        Assign workers to the project documents by calling legal service.

        Args:
            project_id (str): The ID of the project
            token (str): Authentication token

        Returns:
            Dict[str, Any]: Response from legal service containing status and data
        """

        response = await self.client.post(end_point='/legal/assign/workers', config=RequestConfig(params={'project_id': project_id}, cookies=cookies))
        return response
