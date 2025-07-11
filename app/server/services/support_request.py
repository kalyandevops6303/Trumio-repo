from typing import Any, Optional

import app.server.database.core_data as core_service
from app.server.models.support_request import CreatedBy, SupportRequestCreateDB, SupportRequestCreateRequest, SupportRequestResponse
from app.server.services import approval, validations
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.static.enums import FreshdeskTicketPriority, FreshdeskTicketStatus
from app.server.vendor import servicebus
from app.server.vendor.freshdesk import FreshdeskClient, FreshDeskTicketCreateRequest


async def create_support_request(
    support_request: SupportRequestCreateRequest, token: dict[str, Any], team_id: Optional[str] = None, support_request_type: enums.SupportRequestType = enums.SupportRequestType.EMAIL
) -> dict[str, str]:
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
        'type': support_request_type,
        'issue_type': support_request.issue_type,
        'description': support_request.description,
        # 'metadata': {'to_email': support_request.to_email, 'cc_email': support_request.cc_email},
        'created_by': entity,
        'missing_name': support_request.missing_name,
        'approval_id': approval_id,
    }
    # if support_request.issue_type == SupportIssueTypesChoices.REPORT.value:
    #     support_request_data['metadata'].update(support_request.support_metadata.model_dump())

    await core_service.create_one(Collections.SUPPORT_REQUESTS, SupportRequestCreateDB(**support_request_data).model_dump())

    issue_name = None
    if support_request.issue_type:
        issue_name = await get_issue_name_for_type(support_request.issue_type, support_request_type, token['user_type'])

    if support_request_type == enums.SupportRequestType.EMAIL:
        if user['email'] in support_request.cc_email:
            support_request.cc_email.remove(user['email'])
        notification_data = {'notification_type': 'SUPPORT_QUERY_RECEIVED', 'to_entity_emails': [user['email']], 'to_cc_emails': support_request.cc_email, 'metadata': {'issue_type': issue_name}}
        await servicebus.send_event_to_bus([notification_data])

    if support_request_type == enums.SupportRequestType.FRESHDESK:
        await FreshdeskClient(client_type=user['user_type']).create_ticket(
            FreshDeskTicketCreateRequest(
                email=user['email'],
                type=issue_name,
                description=f'{support_request.description}\nMissing Name: {support_request.missing_name}' if support_request.missing_name else support_request.description,
                subject=issue_name if issue_name else 'Support Request',
                priority=FreshdeskTicketPriority.MEDIUM,
                status=FreshdeskTicketStatus.OPEN,
            )
        )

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


async def get_support_issue_types(support_request_type: enums.SupportRequestType = enums.SupportRequestType.EMAIL, entity_type: Optional[enums.Role] = None) -> list[dict[str, Any]]:
    """
    Gets all issue types for support requests

    Returns:
        list[dict[str, Any]]: list of issue types for support requests
    """
    data_filter = {
        'type': enums.DropdownConfigTypes.SUPPORT_ISSUE_TYPE.value if support_request_type == enums.SupportRequestType.EMAIL else enums.DropdownConfigTypes.SUPPORT_ISSUE_TYPE_FLEXTERNSHIP.value
    }
    if support_request_type == enums.SupportRequestType.FRESHDESK:
        data_filter['entity'] = entity_type
    issue_types = await core_service.read_one(Collections.DROPDOWN_CONFIG, data_filter=data_filter)
    return issue_types['data'] if issue_types else []


async def get_issue_name_for_type(issue_type: str, support_request_type: enums.SupportRequestType = enums.SupportRequestType.EMAIL, entity_type: Optional[enums.Role] = None) -> str:
    """
    Gets the issue name for a particular issue type

    Returns:
        str: Issue name of the issue type
    """
    data_filter = {
        'type': enums.DropdownConfigTypes.SUPPORT_ISSUE_TYPE.value if support_request_type == enums.SupportRequestType.EMAIL else enums.DropdownConfigTypes.SUPPORT_ISSUE_TYPE_FLEXTERNSHIP.value
    }
    if support_request_type == enums.SupportRequestType.FRESHDESK:
        data_filter['entity'] = entity_type

    issue_types = await core_service.read_one(Collections.DROPDOWN_CONFIG, data_filter=data_filter)

    for issue in issue_types['data']:
        if issue['type'] == issue_type:
            return issue['name']
    return ''


async def get_support_requests_paginated(enitity_id: str, issue_types: list[str], page: int, page_size: int) -> list[dict[str, Any]]:
    """
    Gets support requests for the entitiy_id with the issue_types

    Args:
        entity_id: Id of the entity for support requests
        issue_types: List of issue_types to get support request for
        page: Page number of the resulting support requests result
        page_size: Page size of the resulting support requests result

    Returns:
        list[dict[str, Any]]: List of dictionaries representing support requests
    """

    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'created_by.entity_id': enitity_id, 'issue_type': {'$in': issue_types}}},
        {'$lookup': {'from': Collections.APPROVALS, 'localField': 'approval_id', 'foreignField': '_id', 'as': 'approval'}},
        {'$unwind': {'path': '$approval', 'preserveNullAndEmptyArrays': True}},
    ]

    support_requests = await core_service.query_read(collection_name=Collections.SUPPORT_REQUESTS, aggregate=aggregate_query, page=page, page_size=page_size, paging_data=True)

    support_requests_response = [
        SupportRequestResponse(approval_status=support_request.get('approval', {}).get('status', None), id=str(support_request['_id']), missing_name=support_request['missing_name']).model_dump()
        for support_request in support_requests['data']
    ]
    support_requests['data'] = support_requests_response

    return support_requests


# async def check_report_submission(reported_entity_id: str, reported_entity_type: str, entity_id: str) -> dict[str, Any]:
#     """
#     Checks if a report has been done by a user for the reported_entity_type and reported_entity_id

#     Args:
#         reported_entity_id: Id of the entity which is reported
#         reported_entity_type: Type of the entity which is reported
#         entity_id: Id of the entity for support requests

#     Returns:
#         dict[str, Any]: Dictionary containing has_reported_submitted with a boolean
#     """

#     data = {'has_report_submitted': False}

#     report_support_requests = await core_service.read_one(
#         collection_name=Collections.SUPPORT_REQUESTS,
#         data_filter={
#             'created_by.entity_id': entity_id,
#             'metadata.reported_entity_id': reported_entity_id,
#             'metadata.reported_entity_type': reported_entity_type,
#             'issue_type': enums.SupportIssueTypesChoices.REPORT.value,
#         },
#     )

#     if report_support_requests:
#         data['has_report_submitted'] = True

#     return data


async def delete_support_request(support_request_id: str):
    """
    Deletes a support request for the support_request_id

    Raises:
        HTTPException: If support request is not found
    """

    await validations.check_support_request(support_request_id)
    await core_service.delete_one(Collections.SUPPORT_REQUESTS, support_request_id)
