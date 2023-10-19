from typing import Any

from app.server.database import core_data as core_service
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.vendor.cometchat.chat_models import CometChatUserCreateRequest, CometChatUserUpdateRequest, GroupCreateRequest, GroupMetadata
from app.server.vendor.cometchat.client import comet_chat_client


async def create_user(token: dict[str, Any]) -> dict[str, Any]:
    """
    Create a user in CometChat using the provided token.

    Args:
        token (dict[str, Any]): The token containing user information.

    Returns:
        dict[str,Any]: The response from the CometChat API.
    """
    # Extract user_id and user_type from the token
    user_id: str = token['user_id']
    user_type: str = token['user_type']
    user_collection = ''

    # Login the user in CometChat
    login_response = await comet_chat_client.login_user(uid=user_id, force=True)

    # Check if login was successful
    if not login_response.get('error'):
        return login_response

    # Determine the user collection based on the user_type
    if user_type == enums.Role.CLIENT:
        user_collection = Collections.CLIENT_INFO
    elif user_type == enums.Role.TALENT:
        user_collection = Collections.TALENT_INFO

    # Get user details from the user collection
    user_details = await core_service.read_one(user_collection, {'user_id': user_id})

    # Get user information from the USERS collection
    user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})

    # Get user's first name, last name, and email
    user_first_name = user_details.get('first_name')
    user_last_name = user_details.get('last_name')
    user_email = user.get('email')

    # Set first name and last name to user_email if not available in user_details
    first_name = user_first_name or user_email
    last_name = user_last_name or user_email

    # Get image_uri from user_details or set it to None
    image_uri = user_details.get('image_uri') or None

    # Create a CometChat user object
    comet_user = {'uid': user_id, 'name': f'{first_name} {last_name}', 'avatar': image_uri, 'role': user_type}

    # Create the user in CometChat
    return await comet_chat_client.create_user(CometChatUserCreateRequest(**comet_user))


async def update_user(user_details: dict[str, Any]) -> dict[str, Any]:
    """
    Update the user details in the CometChat user database.

    Args:
        user_details (dict): A dictionary containing the user details.
    Returns:
        dict[str,Any]: The updated user object.
    """
    # Extract the user details from the input dictionary
    user_id = user_details['user_id']
    first_name = user_details['first_name']
    last_name = user_details['last_name']

    # Set the image URI to None if it is not provided
    image_uri = user_details['image_uri'] or None

    # Create a dictionary representing the user in CometChat format
    comet_user = {'name': f'{first_name} {last_name}', 'avatar': image_uri}

    # Update the user in the CometChat user database
    return await comet_chat_client.update_user(user_id, CometChatUserUpdateRequest(**comet_user))


async def create_group(project_id: str) -> dict[str, Any]:
    """
    Creates a group for a project in Comet Chat.

    Args:
        project_id (str): The ID of the project.

    Returns:
        dict[str,Any]: A dictionary containing the group details.
    """
    # Retrieve project details from the database
    project_details = await core_service.read_one(Collections.PROJECTS, {'project_id': project_id})

    # Retrieve the accepted bid for the project
    bid = await core_service.read_one(Collections.BIDS, data_filter={'project_id': project_id, 'status': enums.BidStatus.ACCEPTED})

    # Get the user_ids of the workers from the bid
    workers = [worker['user_id'] for worker in bid['workers']]

    # Create group metadata
    metadata = GroupMetadata()

    # Define the group members
    group_members = {'admins': [project_details['client_user_id']], 'participants': workers}

    # Construct the group details
    group_details = {'guid': project_details['_id'], 'name': project_details['details']['name'], 'metadata': metadata.dict(), 'members': group_members}

    # Create the group using Comet Chat API
    return await comet_chat_client.create_group(GroupCreateRequest(**group_details))
