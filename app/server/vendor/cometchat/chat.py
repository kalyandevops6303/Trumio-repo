from typing import Any

from app.server.http_client.http_client import RequestConfig, RestClient
from app.server.logger.custom_logger import logger
from app.server.vendor.cometchat.chat_models import CometChatUserCreateRequest, CometChatUserUpdateRequest, Endpoints, GroupCreateRequest, MemberScopes


class CometChat:
    _base_headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}

    def __init__(self, app_id: str, region: str, api_key: str):
        self._server = f'https://{app_id}.api-{region}.cometchat.io/v3'
        self._base_headers['apiKey'] = api_key
        self._rest_client = RestClient(self._server)

    async def create_user(self, user_data: CometChatUserCreateRequest) -> dict[str, Any]:
        user_data = user_data.model_dump(exclude_none=True)
        response = await self._rest_client.post(Endpoints.USERS, config=RequestConfig(body=user_data, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def delete_user(self, uid: str, params: dict[str, Any] = None, body: dict[str, Any] = None) -> dict[str, Any]:
        response = await self._rest_client.delete(Endpoints.USER.value.format(uid=uid), config=RequestConfig(params=params, body=body, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def login_user(self, uid: str, force: bool = False) -> dict[str, Any]:
        response = await self._rest_client.post(Endpoints.USER_AUTH_TOKEN.value.format(uid=uid), config=RequestConfig(body={'force': force}, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def update_user(self, uid: str, user_data: CometChatUserUpdateRequest) -> dict[str, Any]:
        user_data = user_data.model_dump(exclude_none=True)
        response = await self._rest_client.put(Endpoints.USER.value.format(uid=uid), config=RequestConfig(body=user_data, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def get_user(self, uid: str) -> dict[str, Any]:
        response = await self._rest_client.get(Endpoints.USER.value.format(uid=uid), config=RequestConfig(headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def fetch_users(self, params: dict[str, Any] = None) -> dict[str, Any]:
        response = await self._rest_client.get(Endpoints.USERS, config=RequestConfig(params=params, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def create_group(self, group_data: GroupCreateRequest) -> dict[str, Any]:
        group_data = group_data.model_dump(exclude_none=True)
        response = await self._rest_client.post(Endpoints.GROUPS, config=RequestConfig(body=group_data, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def fetch_groups(self, params: dict[str, Any] = None) -> dict[str, Any]:
        response = await self._rest_client.get(Endpoints.GROUPS, config=RequestConfig(params=params, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def delete_group(self, guid: str) -> dict[str, Any]:
        response = await self._rest_client.delete(Endpoints.GROUP.value.format(guid=guid), config=RequestConfig(headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def add_group_members(self, guid, members: MemberScopes = None) -> dict[str, Any]:
        members = members.model_dump(exclude_none=True)
        response = await self._rest_client.post(Endpoints.GROUP_MEMBERS.value.format(guid=guid), config=RequestConfig(body=members, headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def remove_group_member(self, guid, uid) -> dict[str, Any]:
        response = await self._rest_client.delete(Endpoints.GROUP_MEMBER.value.format(guid=guid, uid=uid), config=RequestConfig(headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return response

    async def get_unread_message_count(self, uid) -> int:
        self._base_headers['onBehalfOf'] = uid
        response = await self._rest_client.get(Endpoints.CONVERSATIONS, config=RequestConfig(headers=self._base_headers))
        if response.get('error'):
            logger.error(response.get('error'))
        return sum(int(conversation['unreadMessageCount']) for conversation in response['data'])
