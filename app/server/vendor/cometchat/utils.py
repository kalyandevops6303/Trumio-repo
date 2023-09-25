from typing import Any

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.static import collections, enums
from app.server.vendor.cometchat.chat import CometChat
from app.server.vendor.cometchat.chat_models import CometChatUserCreateRequest, CometChatUserUpdateRequest, GroupCreateRequest, GroupMetadata


def create_comet_chat_instance() -> CometChat:
    app_id = config.COMET_CHAT_APPID
    region = config.COMET_CHAT_REGION
    api_key = config.COMET_CHAT_API_KEY
    return CometChat(app_id, region, api_key)


async def create_user(token: dict[str, Any]):
    user_id: str = token['user_id']
    user_type: str = token['user_type']
    comet_chat = create_comet_chat_instance()
    login_response = await comet_chat.login_user(uid=user_id, force=True)
    if not login_response.get('error'):
        return login_response
    if user_type == enums.Role.CLIENT:
        user_collection = collections.Collections.CLIENT_INFO
    elif user_type == enums.Role.TALENT:
        user_collection = collections.Collections.TALENT_INFO
    user_details = await core_service.read_one(user_collection, {'user_id': user_id})
    user = await core_service.read_one(collections.Collections.USERS, data_filter={'_id': user_id})
    user_first_name = user_details.get('first_name')
    user_last_name = user_details.get('last_name')
    user_email = user.get('email')
    first_name = user_first_name or user_email
    last_name = user_last_name or user_email
    image_uri = user_details.get('image_uri') or None
    comet_user = {'uid': user_id, 'name': f'{first_name} {last_name}', 'avatar': image_uri, 'role': user_type}
    return await comet_chat.create_user(CometChatUserCreateRequest(**comet_user))


async def update_user(user_details: dict[str, Any]):
    user_id = user_details['user_id']
    first_name = user_details['first_name']
    last_name = user_details['last_name']
    image_uri = user_details['image_uri'] or None
    comet_user = {'name': f'{first_name} {last_name}', 'avatar': image_uri}
    comet_chat = create_comet_chat_instance()
    return await comet_chat.update_user(user_id, CometChatUserUpdateRequest(**comet_user))


async def create_group(project_id: str):
    project_details = await core_service.read_one(collections.Collections.PROJECTS, {'project_id': project_id})
    bid = await core_service.read_one(collections.Collections.BIDS, data_filter={'project_id': project_id, 'status': enums.BidStatus.ACCEPTED})
    workers = [worker['user_id'] for worker in bid['workers']]
    metadata = GroupMetadata()
    group_members = {'admins': [project_details['client_user_id']], 'participants': workers}
    group_details = {'guid': project_details['_id'], 'name': project_details['details']['name'], 'metadata': metadata.dict(), 'members': group_members}
    comet_chat = create_comet_chat_instance()
    return await comet_chat.create_group(GroupCreateRequest(**group_details))
