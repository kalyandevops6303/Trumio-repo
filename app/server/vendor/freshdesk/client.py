import base64

from fastapi import HTTPException, status

from app.server.config.config import FRESHDESK_CLIENT_API_KEY, FRESHDESK_CLIENT_API_URL, FRESHDESK_TALENT_API_KEY, FRESHDESK_TALENT_API_URL
from app.server.http_client.http_client import RequestConfig, RestClient
from app.server.static.enums import Role
from app.server.vendor.freshdesk.model import FreshDeskTicketCreateRequest


class FreshdeskClient:
    def __init__(self, client_type: Role):
        self.base_url = FRESHDESK_TALENT_API_URL if client_type == Role.TALENT else FRESHDESK_CLIENT_API_URL
        self.api_key = FRESHDESK_TALENT_API_KEY if client_type == Role.TALENT else FRESHDESK_CLIENT_API_KEY
        self.client = RestClient(base_url=self.base_url)

    def get_headers(self):
        auth_string = f'{self.api_key}:X'
        encoded_auth = base64.b64encode(auth_string.encode()).decode()
        return {'Content-Type': 'application/json', 'Authorization': f'Basic {encoded_auth}'}

    async def create_ticket(self, create_request: FreshDeskTicketCreateRequest):
        try:
            url = '/api/v2/tickets'
            config = RequestConfig(body=create_request.model_dump(exclude_none=True), headers=self.get_headers())
            response = await self.client.post(url, config, raise_for_status=True)
            return response
        except HTTPException as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error.detail) from error

    async def get_all_tickets(self):
        url = '/api/v2/tickets'
        config = RequestConfig(headers=self.get_headers())
        return await self.client.get(url, config)
