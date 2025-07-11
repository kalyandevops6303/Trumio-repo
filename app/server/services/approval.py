from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.approval import ApprovalCreateDB
from app.server.models.custom_types import EmailStr
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.static.constants import ISSUE_TYPE_TO_APPROVAL_CONFIG


async def is_approval_status_pending(enitity_id: str, missing_name: str) -> bool:
    """
    Check if a pending approval already exists for the missing name.

    Args:
        entity_id: Id of the entity for support_request
        missing_name: Missing name of the support_request

    Raises:
        HTTPException: if pending approval is found
    Returns:
        True if no pending approval is found for the missing_name
    """

    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'created_by.entity_id': enitity_id, 'missing_name': missing_name}},
        {'$lookup': {'from': Collections.APPROVALS, 'localField': 'approval_id', 'foreignField': '_id', 'as': 'approval'}},
        {'$unwind': {'path': '$approval', 'preserveNullAndEmptyArrays': True}},
    ]

    approval = await core_service.query_read(collection_name=Collections.SUPPORT_REQUESTS, aggregate=aggregate_query)

    if approval and approval[0]['approval']['status'] == enums.ApprovalType.IN_PROCESS.value:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_INVALID_SUPPORT_REQUEST_MISSING_NAME_EXISTS)

    return True


async def create_approval_for_support_request(user_email: EmailStr, missing_name: str, issue_type: Optional[str] = None) -> dict[str, Any]:
    """
    Creates an approval object for the user_email

    Args:
        user_email: Email of the user
        missing_name: Missing name of the support_request
        issue_type: Type of issue for support request

    Returns:
        dict[str, Any]: Dictionary representing an approval object
    """
    management = ISSUE_TYPE_TO_APPROVAL_CONFIG.get(issue_type, ('', ''))[1] if issue_type else 'SUPPORT_REQUEST'
    path = ISSUE_TYPE_TO_APPROVAL_CONFIG.get(issue_type, ('', ''))[0] if issue_type else ''
    approval = ApprovalCreateDB(user_email=user_email, method='POST', management=management, path=path, request_body={'name': missing_name})
    return await core_service.create_one(Collections.APPROVALS, approval.model_dump())


async def get_approval_count_by_status(enitity_id: str, issue_types: list[str]) -> dict[str, int]:
    """
    Gets count of pending and resolved requests by issue_type.

    Args:
        entity_id: Id of the entity for support request count
        missing_name: Missing name of the support_request

    Returns:
        dict[str, int] Dictionary of pending and resolved count
    """

    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'created_by.entity_id': enitity_id, 'issue_type': {'$in': issue_types}}},
        {'$lookup': {'from': Collections.APPROVALS, 'localField': 'approval_id', 'foreignField': '_id', 'as': 'approval'}},
        {'$unwind': {'path': '$approval', 'preserveNullAndEmptyArrays': False}},
        {'$group': {'_id': '$approval.status', 'count': {'$count': {}}}},
    ]

    approval = await core_service.query_read(collection_name=Collections.SUPPORT_REQUESTS, aggregate=aggregate_query)
    approval_dict = {item['_id']: item['count'] for item in approval}

    approved_count = approval_dict.get(enums.ApprovalType.APPROVED.value, 0)
    in_process_count = approval_dict.get(enums.ApprovalType.IN_PROCESS.value, 0)

    return {'pending_requests': in_process_count, 'approved_requests': approved_count}
