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
    comet_user = {'uid': user_id, 'name': f'{first_name} {last_name}', 'avatar': image_uri, 'role': user_type, 'metadata': await get_metadata(user_details, token)}
    # Create the user in CometChat
    return await comet_chat_client.create_user(CometChatUserCreateRequest(**comet_user))


async def update_user(user_details: dict[str, Any], token: dict[str, Any]) -> dict[str, Any]:
    """
    Updates a user in the user database.

    Args:
        user_details (dict[str, Any]): A dictionary containing the details of the user.
        token (dict[str, Any]): A dictionary containing the authentication token.

    Returns:
        dict[str, Any]: A dictionary representing the updated user details.
    """
    # Extract the user details from the input dictionary
    user_id = user_details['user_id']
    first_name = user_details['first_name']
    last_name = user_details['last_name']

    # Set the image URI to None if it is not provided
    image_uri = user_details['image_uri'] or None
    metadata = await get_metadata(user_details, token)
    # Create a dictionary representing the user in CometChat format
    comet_user = {'name': f'{first_name} {last_name}', 'avatar': image_uri, 'metadata': metadata}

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
    group_details = {'guid': project_details['_id'], 'name': project_details['details']['name'], 'metadata': metadata.model_dump(), 'members': group_members}

    # Create the group using Comet Chat API
    return await comet_chat_client.create_group(GroupCreateRequest(**group_details))


async def get_metadata(user_details: dict[str, Any], token: dict[str, Any]) -> dict[str, Any]:
    """
    Retrieve metadata based on user details and token.

    Args:
        user_details: A dictionary containing user details.
        token: A dictionary containing the user token.

    Returns:
        A dictionary containing the metadata.
    """
    # Extract user_id and user_type from the token
    user_id = token['user_id']
    user_type = token['user_type']

    # Retrieve user and user_availability based on user_id
    user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})
    user_availability = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id})

    # Initialize metadata dictionary
    metadata: dict[str, Any] = {}

    if user_type == enums.Role.TALENT:
        # Retrieve 'about' from user_details, default to an empty string if not available
        metadata['about'] = user_details.get('tagline') or ''

        # Retrieve talent_role_filter from user_details, default to an empty string if not available
        talent_role_filter = user_details.get('role') or ''

        # Retrieve talent_role based on talent_role_filter
        talent_role = await core_service.read_one(Collections.TALENT_ROLES, data_filter={'_id': talent_role_filter})

        # Retrieve 'name' from talent_role, default to an empty string if not available
        metadata['title'] = talent_role.get('name') or ''
    else:
        # Retrieve 'about' from user_details, default to an empty string if not available
        metadata['about'] = user_details.get('company_tagline') or ''

        # Retrieve 'title' from user_details, default to an empty string if not available
        metadata['title'] = user_details.get('title') or ''

    # Populate '@private' with 'email' and 'contactNumber' from user
    metadata['@private'] = {'email': user.get('email') or '', 'contactNumber': f'{user.get("country_code")}-{user.get("phone")}'}
    metadata['email'] = user.get('email') or ''
    metadata['contactNumber'] = f'{user.get("country_code")}-{user.get("phone")}'
    if user_availability:
        # Retrieve 'weekdays_avl' and 'weekends_avl' from user_availability if available
        metadata['availability'] = {'weekdays_avl': user_availability.get('weekdays_avl') or None, 'weekends_avl': user_availability.get('weekends_avl') or None}

    return metadata


async def get_user(user_id: str) -> dict[str, Any]:

    response = await comet_chat_client.get_user(user_id)
    return {} if response.get('error') else response
