import httpx

from app.server.config.config import FRESHDESK_API_URL, FRESHDESK_CLIENT_API_KEY, FRESHDESK_TALENT_API_KEY
from app.server.static.enums import Role
from app.server.vendor.freshdesk.model import FreshDeskTicketCreateRequest


class FreshdeskClient:
    def __init__(self, client_type: Role):
        self.base_url = FRESHDESK_API_URL
        self.api_key = FRESHDESK_TALENT_API_KEY if client_type == Role.TALENT else FRESHDESK_CLIENT_API_KEY

    def get_headers(self):
        return {'Content-Type': 'application/json'}

    async def create_ticket(self, create_request: FreshDeskTicketCreateRequest):
        url = f'{self.base_url}/api/v2/tickets'
        headers = self.get_headers()
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, auth=(self.api_key, 'X'), json=create_request.dict())
            response.raise_for_status()
            return response.json()

    async def get_all_tickets(self):
        url = f'{self.base_url}/api/v2/tickets'
        headers = self.get_headers()
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, auth=(self.api_key, 'X'))
            response.raise_for_status()
            return response.json()
