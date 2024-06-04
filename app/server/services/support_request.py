import asyncio
from typing import Any, Optional

import app.server.database.core_data as core_service
from app.server.models.support_request import CreatedBy, SupportRequestCreateDB, SupportRequestCreateRequest
from app.server.services import approval, validations
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.vendor.notification.master import Notification


async def create_support_request(support_request: SupportRequestCreateRequest, token: dict[str, Any], team_id: Optional[str] = None) -> dict[str, str]:
    """
    Creates a support request along with approval and sends an email for support request received

    Args:
        support_request (SupportRequestCreateRequest): Stores body of support request
        token (dict[str, Any]): JWT token with user_id and user_type
        team_id (str): id of the team_info collection

    Returns:
        dict[str, str]: Dictionary containing success message of the request
    Raises:
        HTTPException: If entity is not found
    """

    entity: CreatedBy = await create_created_by_instance(token, team_id)
    user = await validations.check_user(token['user_id'])
    approval_id = ''
    if support_request.missing_name:
        await approval.is_approval_status_pending(entity.entity_id, support_request.missing_name)
        approval_id = (await approval.create_approval_for_support_request(user['email'], support_request.missing_name, support_request.issue_type))['_id']

    support_request_data = {
        'type': enums.SupportRequestType.EMAIL,
        'issue_type': support_request.issue_type,
        'description': support_request.description,
        'metadata': {'to_email': support_request.to_email, 'cc_email': support_request.cc_email},
        'created_by': entity,
        'missing_name': support_request.missing_name,
        'approval_id': approval_id,
    }

    await core_service.create_one(Collections.SUPPORT_REQUESTS, SupportRequestCreateDB(**support_request_data))

    issue_name = await get_issue_name_for_type(support_request.issue_type)
    if user['email'] in support_request.cc_email:
        support_request.cc_email.remove(user['email'])
    notification = Notification('SUPPORT_QUERY_RECEIVED', to_entity_emails=[user['email']], to_cc_emails=support_request.cc_email, metadata={'issue_type': issue_name})
    asyncio.create_task(notification.send_notifications(store_email_notification=False))

    return {'status': 'SUCCESS', 'message': 'Support request has been created successfully!'}


async def create_created_by_instance(token: dict[str, Any], team_id: Optional[str] = None) -> CreatedBy:
    """
    Creates a 'CreatedBy' instance for entity and performs the validations

    Args:
        token (dict[str, Any]): JWT token with user_id and user_type
        team_id (str): id of the team_info collection

    Returns:
        CreatedBy: Instance of 'CreatedBy' model
    Raises:
        HTTPException: If entity is not found
    """

    entity_type = token['user_type']
    entity_id = token['user_id']

    existing_entity = await (validations.check_talent(entity_id) if entity_type == enums.Entity.TALENT.value else validations.check_client(entity_id))

    if team_id:
        return await handle_team_context(team_id, existing_entity)

    return CreatedBy(entity_type=entity_type, entity_id=entity_id)


async def handle_team_context(team_id: str, existing_entity: dict[str, Any]) -> CreatedBy:
    existing_team = await validations.check_team(team_id)
    entity_type = existing_team['team_type']

    await validations.check_team_member(existing_team['_id'], existing_entity['user_id'])

    return CreatedBy(entity_type=entity_type, entity_id=team_id, team_member_id=existing_entity['user_id'])


async def get_support_request_count(token: dict[str, Any], team_id: Optional[str] = None) -> dict[str, Any]:
    """
    Gets a dictionary of support request count

    Args:
        token (dict[str, Any]): JWT token with user_id and user_type
        team_id (str | None, optional): id of the team_info collection
    Raises:
        HTTPException: If user/team is not found

    Returns:
        dict[str, Any]: Count of support requests
    """

    entity_id = token['user_id']
    entity_type = token['user_type']
    existing_entity = await (validations.check_talent(entity_id) if entity_type == enums.Entity.TALENT.value else validations.check_client(entity_id))

    if team_id:
        existing_team = await validations.check_team(team_id)
        entity_type = existing_team['team_type']
        await validations.check_team_member(existing_team['_id'], existing_entity['user_id'])
        entity_id = team_id

    tools_and_skills_count = await approval.get_approval_count_by_status(entity_id, ['missing_skill', 'missing_tool'])
    education_institute_count = await approval.get_approval_count_by_status(entity_id, ['missing_institute'])

    return {'education': education_institute_count, 'tools_and_skills': tools_and_skills_count}


async def get_support_issue_types() -> list[dict[str, Any]]:
    """
    Gets all issue types for support requests

    Returns:
        list[dict[str, Any]]: list of issue types for support requests
    """
    issue_types = await core_service.read_one(Collections.DROPDOWN_CONFIG, data_filter={'type': enums.DropdownConfigTypes.SUPPORT_ISSUE_TYPE.value})
    return issue_types['data'] if issue_types else []


async def get_issue_name_for_type(issue_type: str) -> str:
    """
    Gets the issue name for a particular issue type

    Returns:
        str: Issue name of the issue type
    """
    issue_types = await core_service.read_one(Collections.DROPDOWN_CONFIG, data_filter={'type': enums.DropdownConfigTypes.SUPPORT_ISSUE_TYPE.value})
    for issue in issue_types['data']:
        if issue['type'] == issue_type:
            return issue['name']
    return ''
