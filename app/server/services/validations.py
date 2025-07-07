from enum import Enum
from typing import Any, Optional, TypeVar

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services import validators_helper
from app.server.services.talent_onboarding import get_user_profile_percentage
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils.date_utils import get_current_timestamp

EnumType = TypeVar('EnumType', bound=Enum)  # pylint: disable=invalid-name


def get_enum_value(enum_class: type[EnumType], value: str) -> EnumType:
    """
    Convert a string to the corresponding enum value.

    Args:
        enum_class: The Enum class to use.
        value: The string representation of the enum value.

    Returns:
        The corresponding enum value.

    Raises:
        ValueError: If the value is not a valid enum member.
    """
    try:
        return enum_class(value)
    except ValueError as exc:
        raise ValueError(f'{value!r} is not a valid value for enum {enum_class.__name__}') from exc


async def check_user(user_id: str):
    """
    Check if a user exists for a given ID.

    Args:
        user_id: The ID of the talent.
    Returns:
        The existing user information if found.
    """

    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id, 'is_deleted': False})
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    return existing_user


async def check_super_admin(super_admin_id: str):
    existing_super_admin = await core_service.read_one(Collections.ADMINS, data_filter={'_id': super_admin_id, 'is_deleted': False, 'user_type': enums.Role.SUPER_ADMIN.value})
    if not existing_super_admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SUPER_ADMIN_NOT_FOUND)
    return existing_super_admin


async def check_talent(talent_id: str):
    """
    Check if a talent exists for a given talent ID.

    Args:
        talent_id: The ID of the talent.
    Returns:
        The existing talent information if found.
    """

    existing_talent = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': talent_id, 'is_deleted': False})
    if not existing_talent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    return existing_talent


async def check_team(team_id: str):
    """
    Check team by team id and return the
    existing team information.

    Args:
        team_id: The id of the team to be checked.
    Returns:
        The existing team information.
    """

    existing_team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': team_id, 'is_deleted': False})
    if not existing_team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)

    return existing_team


async def check_team_member(team_id: str, talent_id: str):
    """
    Checks if a team member exists in a specific team.

    Args:
        team_id: The ID of the team.
        talent_id: The ID of the talent.
    Returns:
        The existing team member.
    """

    existing_team_member = await core_service.read_one(Collections.TEAM_MEMBERS, data_filter={'team_id': team_id, 'user_id': talent_id, 'is_deleted': False})
    if not existing_team_member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'Team member not found: {talent_id}')

    return existing_team_member


async def check_client(client_id: str):
    """
    Check if a client exists for a given client ID.

    Args:
        client_id: The ID of the client.
    Returns:
        The existing client information if found.
    """

    existing_client = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': client_id, 'is_deleted': False})
    if not existing_client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)

    return existing_client


async def check_client_with_app_roles(client_id: str):
    """
    Check if a client exists for a given client ID and fetch the app roles

    Args:
        client_id: The ID of the client.
    Returns:
        The existing client information if found.
    """
    client_aggregate_query: list[dict[str, Any]] = [
        {'$match': {'user_id': client_id, 'is_deleted': False}},
        {'$lookup': {'from': Collections.USERS, 'localField': 'user_id', 'foreignField': '_id', 'as': 'user_details'}},
        {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': False}},
        {
            '$lookup': {
                'from': Collections.APP_ROLES,
                'let': {'app_roles': {'$ifNull': ['$user_details.app_roles', []]}},
                'pipeline': [{'$match': {'$expr': {'$in': ['$_id', '$$app_roles']}}}, {'$project': {'name': 1, '_id': 0}}],
                'as': 'app_roles',
            }
        },
    ]
    existing_client = await core_service.query_read(Collections.CLIENT_INFO, client_aggregate_query)
    if not existing_client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)
    existing_client = existing_client[0]
    if not existing_client['app_roles']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client has no app roles')
    existing_client['app_roles'] = [app_role['name'] for app_role in existing_client.get('app_roles', [])]
    return existing_client


async def validate_client_department_access(user_id: str, department_id: str):
    await check_department(department_id)
    existing_client = await check_client_with_app_roles(user_id)
    if enums.Role.CORPORATE_ADMIN in existing_client['app_roles']:
        return True
    if enums.Role.DEPARTMENT_ADMIN in existing_client['app_roles']:
        user_org_department_scopes = await core_service.read_many(
            Collections.USER_ORGANIZATION_SCOPE,
            {'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT, 'assigned_to.entity_id': existing_client['user_id'], 'is_deleted': False, 'status': enums.OrganizationUnitStatus.ACTIVE},
        )
        user_org_department_ids = {user_org_scope['org_unit']['unit_id'] for user_org_scope in user_org_department_scopes}
        if department_id not in user_org_department_ids:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Client does not have access to this department')
    if enums.Role.PROJECT_ADVISOR in existing_client['app_roles']:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Project advisor does not have access to departments')


async def validate_client_cohort_access(user_id: str, cohort_id: str):
    existing_client = await check_client_with_app_roles(user_id)
    existing_cohort = await core_service.read_one(Collections.COHORT, data_filter={'_id': cohort_id, 'is_deleted': False})
    if not existing_cohort:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Cohort not found')
    if enums.Role.CORPORATE_ADMIN in existing_client['app_roles']:
        return True
    if enums.Role.DEPARTMENT_ADMIN in existing_client['app_roles']:
        user_org_department_scopes = await core_service.read_many(
            Collections.USER_ORGANIZATION_SCOPE,
            {'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT, 'assigned_to.entity_id': existing_client['user_id'], 'is_deleted': False, 'status': enums.OrganizationUnitStatus.ACTIVE},
        )
        user_org_department_ids = {user_org_scope['org_unit']['unit_id'] for user_org_scope in user_org_department_scopes}
        if existing_cohort['department_id'] not in user_org_department_ids:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Client does not have access to the cohort')


async def check_admin(admin_id: str):
    """
    Check if a client exists for a given client ID.

    Args:
        client_id: The ID of the client.
    Returns:
        The existing client information if found.
    """

    existing_admin = await core_service.read_one(Collections.ADMINS, data_filter={'_id': admin_id, 'is_deleted': False})
    if not existing_admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_ADMIN_NOT_FOUND)

    return existing_admin


async def check_client_org_admin(org_slug_id: str):
    """
    Returns the org client admin for the org slug id

    """
    existing_client_admin = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'org_slug_id': org_slug_id, 'is_deleted': False, 'is_org_admin': True})
    if not existing_client_admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)

    return existing_client_admin


async def check_project(project_id: str):
    """
    Check project existence and status.

    Args:
        project_id: The ID of the project to be checked.
    Returns:
        The existing project if it exists.
    """

    existing_project = await core_service.read_one(Collections.PROJECTS, data_filter={'_id': project_id, 'is_deleted': False})
    if not existing_project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_PROJECT_NOT_FOUND)

    return existing_project


async def check_flextern_project(project_id: str):
    """
    Check project existence and status.

    Args:
        project_id: The ID of the project to be checked.
    Returns:
        The existing project if it exists.
    """

    existing_project = await core_service.read_one(Collections.FLEXTERN_PROJECTS, data_filter={'_id': project_id, 'is_deleted': False})
    if not existing_project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_PROJECT_NOT_FOUND)

    return existing_project


async def check_bid(bid_id: str):
    """
    Check bid existence and status.

    Args:
        bid_id: The ID of the bid to be checked.
    Returns:
        The existing bid if it exists.
    """

    existing_bid = await core_service.read_one(Collections.BIDS, data_filter={'_id': bid_id, 'is_deleted': False})
    if not existing_bid:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_BID_NOT_FOUND)

    return existing_bid


async def resolve_user(token: dict[str, Any]):
    """
    Resolves a user based on the provided token.

    Args:
        token: A dictionary containing information about the user token.
    Returns:
        The resolved user.
    """

    collection = Collections.CLIENT_INFO

    if token['user_type'] == enums.Role.TALENT.value:
        collection = Collections.TALENT_INFO

    existing_user = await core_service.read_one(collection, data_filter={'user_id': token['user_id'], 'is_deleted': False})

    if not existing_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    return existing_user


async def check_admin_for_team(team_id: str, user_id: str):
    admin_response = await core_service.read_one(Collections.TEAM_MEMBERS, {'team_id': team_id, 'user_id': user_id, 'member_type': enums.TeamMemberType.ADMIN.value, 'is_deleted': False})
    if not admin_response:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_NOT_A_ADMIN)

    return admin_response


async def check_user_profile(user_id: str, user_type: enums.Role):
    user_profile_percentage = await get_user_profile_percentage(user_id, user_type)
    if user_profile_percentage['profile_completed'] < 70:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_PROFILE_NOT_COMPLETE)
    if user_type == enums.Role.TALENT and await verify_flextern_talent_by_email(user_email=user_id) is True:
        addition_info = await core_service.read_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id, 'is_deleted': False})
        if not addition_info:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_ADDITION_DATA_NOT_FOUND)
    if user_type == enums.Role.TALENT and await verify_flextern_talent_by_email(user_email=user_id) is False:
        user_payment_account = await core_service.read_one(Collections.PAYMENT_ACCOUNTS, {'user_id': user_id, 'is_deleted': False})
        if not user_payment_account:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_PAYMENT_ONBOARDING_NOT_COMPLETE)
        if user_payment_account['status'] != enums.PaymentProfileStatus.ACTIVE:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_PAYMENT_ONBOARDING_NOT_COMPLETE)


async def get_client_delegate_user_ids(user_id: str) -> list[str]:
    """
    Get a list of user IDs for client delegates based on the client type.

    Args:
        user_id (str): The ID of the current user
        is_delegate_flextern_client (bool): Whether the user is a delegate flextern client
        is_flextern_client (bool): Whether the user is a flextern client
        flextern_delegate_client (Optional[dict[str, Any]]): Delegate client information if applicable

    Returns:
        list[str]: List of unique user IDs for client delegates
    """
    client_delegate_user_ids = set()
    is_delegate_flextern_client, flextern_delegate_client = await validators_helper.check_flextern_delegate_client(user_id)
    is_flextern_client, _ = await validators_helper.check_flextern_client(user_id)
    # Handle delegate flextern client case
    if is_delegate_flextern_client:
        # Include current user and the user who invited them
        client_delegate_user_ids.update([user_id, flextern_delegate_client['invited_by']['user_id']])

        # Get all delegates invited by the same inviter
        data_filter = {'invited_by.user_id': flextern_delegate_client['invited_by']['user_id'], 'invitation_type': enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE, 'user_status': 'REGISTERED'}
        delegates = await core_service.read_many(Collections.FLEXTERN_INVITATION, data_filter=data_filter)
        client_delegate_user_ids.update(delegate['invitee']['user_id'] for delegate in delegates)

    # Handle flextern client case
    elif is_flextern_client:
        # Include current user
        client_delegate_user_ids.add(user_id)

        # Get all delegates invited by this user
        data_filter = {'invited_by.user_id': user_id, 'invitation_type': enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE, 'user_status': 'REGISTERED'}
        delegates = await core_service.read_many(Collections.FLEXTERN_INVITATION, data_filter=data_filter)
        client_delegate_user_ids.update(delegate['invitee']['user_id'] for delegate in delegates)

    # Handle regular client case
    else:
        client_delegate_user_ids.add(user_id)

    return list(client_delegate_user_ids)


async def check_support_request(support_request_id: str):
    support_request = await core_service.read_one(Collections.SUPPORT_REQUESTS, {'_id': support_request_id})

    if not support_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_SUPPORT_REQUEST_NOT_FOUND)

    return support_request


async def check_delegate(delegate_user_id: str, is_flextern: bool = True):
    """
    Check if a delegate exists for a given user/client ID.

    Args:
        delegate_user_id: The ID of the client/delegate.
    Returns:
        The existing delegate information if found.
    """

    collection = Collections.FLEXTERN_INVITATION if is_flextern else Collections.DELEGATE_INVITATIONS

    existing_delegate = await core_service.read_one(
        collection, data_filter={'user_status': enums.UserStatus.REGISTERED.value, 'invitee.user_id': delegate_user_id, 'invitation_type': enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE}
    )

    if not existing_delegate:
        # HTTPException not required
        return False

    return existing_delegate


async def check_app_roles(app_roles: Any):
    app_roles_from_db = await core_service.read_many(Collections.APP_ROLES, data_filter={'name': {'$in': list(app_roles)}})

    if not app_roles_from_db or len(list(app_roles_from_db)) != len(list(app_roles)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid app role(s) in request')


async def check_organisation(org_slug_id: str):
    organisation = await core_service.read_one(collection_name=Collections.ORGANIZATION, data_filter={'org_slug_id': org_slug_id})

    if not organisation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Organisation not found')

    return organisation


async def check_corporate_admin_role_in_user(existing_user: dict[str, Any]):

    app_roles = await core_service.read_many(Collections.APP_ROLES, data_filter={'_id': {'$in': existing_user['app_roles']}})

    for app_role in app_roles:
        if app_role['name'] == enums.Role.CORPORATE_ADMIN.value:
            return True

    return False


async def check_active_department(department_ids: set[str]):
    departments = await core_service.read_many(Collections.DEPARTMENT, data_filter={'_id': {'$in': list(department_ids)}, 'status': enums.OrganizationUnitStatus.ACTIVE})
    if not departments:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Department either active or not found')


async def verify_department_ownership(user_id: str, list_of_department_id: list[str]) -> bool:
    """
    Check if the user has access to the list of departments.

    Args:
        user_id(str): The ID of the user to check.
        list_of_department_id(list[str]): A list of department IDs to check.
    Returns:
        True if the user has access to the list of departments, False otherwise.
    """
    assigned_department_ids = await core_service.read_many(
        Collections.USER_ORGANIZATION_SCOPE, data_filter={'assigned_to.entity_id': user_id, 'org_unit.unit_type': 'department', 'status': enums.OrganizationUnitStatus.ACTIVE}
    )
    if not assigned_department_ids:
        # If the user doesn't belong to any departments, they cannot invite to any specific department.
        return False

    own_department_set = {assigned_department['org_unit']['unit_id'] for assigned_department in assigned_department_ids}
    request_department_set = set(list_of_department_id)

    return request_department_set.issubset(own_department_set)


async def verify_cohort_ownership(user_id: str, list_of_cohort_id: list[str]) -> bool:
    """
    Check if the user has access to the list of cohorts.

    Args:
        user_id(str): The ID of the user to check.
        list_of_cohort_id(list[str]): A list of cohort IDs to check.
    Returns:
        True if the user has access to the list of cohorts, False otherwise.
    """
    assigned_cohort_ids = await core_service.read_many(Collections.COHORT, data_filter={'_id': {'$in': list_of_cohort_id}, 'status': enums.OrganizationUnitStatus.ACTIVE})
    department_ids = [cohort['department_id'] for cohort in assigned_cohort_ids]
    return await verify_department_ownership(user_id, department_ids)


async def validate_existing_org_unit(list_of_org_unit_id: list[str], org_unit_type: enums.OrganizationUnitType):
    existing_org_unit = await core_service.read_many(
        collection_name=org_unit_type, data_filter={'_id': {'$in': list_of_org_unit_id}, 'status': enums.OrganizationUnitStatus.ACTIVE, 'is_deleted': False}
    )
    if len(existing_org_unit) != len(set(list_of_org_unit_id)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f'Missing org unit type {org_unit_type} with id {set(list_of_org_unit_id) - {org_unit["_id"] for org_unit in existing_org_unit}}'
        )
    return existing_org_unit


async def check_user_already_onboarded(email: str):
    """
    Check if a user with the given email already exists and is onboarded to the platform.

    Args:
        email: The email address to check.

    Raises:
        HTTPException: If the user already exists and is onboarded.

    Returns:
        The existing user if found otherwise an empty dict
    """
    existing_user = await core_service.read_one(
        Collections.USERS, data_filter={'email': email, 'checkpoint': {'$in': [enums.Checkpoint.ACCOUNT_DETAILS, enums.Checkpoint.PROFILE_DETAILS, enums.Checkpoint.COMPLETE]}}
    )

    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_USER_ALREADY_ONBOARDED)

    return await core_service.read_one(Collections.USERS, data_filter={'email': email})


async def check_active_organisation_invitation(email: str):
    """
    Checks if an active (non-expired) organisation invitation exists for the given email.

    Args:
        email: The email address to check.

    Raises:
        HTTPException: If an active invitation is found.
    """
    existing_invitation = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': email})

    if existing_invitation:
        if get_current_timestamp() < existing_invitation.get('invitee', {}).get('token_expiry', 0):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                # Assuming a localization string exists or will be added
                detail=localization.EXCEPTION_USER_ALREADY_INVITED_TO_ORG,
            )
        return existing_invitation
    # Optionally return the invitation if needed elsewhere,
    # but for just checking and raising, returning None implicitly is fine.
    # return existing_invitation # Or return None


async def check_talent_invited(email: str):
    existing_invitation = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': email})

    if existing_invitation:
        if get_current_timestamp() < existing_invitation['invitee']['token_expiry']:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_USER_ALREADY_INVITED_TO_ORG)

    return existing_invitation


async def find_user_department_ids(user_id: str):
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'assigned_user.entity_id': user_id, 'org_unit.type': 'department'}},
        {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'department_details'}},
        {'$unwind': {'path': '$department_details', 'preserveNullAndEmptyArrays': True}},
        {'$project': {'_id': 0, 'department_id': '$org_unit.unit_id'}},
    ]
    return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate_query)


async def check_department(department_id: str):
    department = await core_service.read_one(Collections.DEPARTMENT, data_filter={'_id': department_id})
    if not department:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Department not found')

    return department


async def check_cohort(cohort_id: str):
    cohort = await core_service.read_one(Collections.COHORT, data_filter={'_id': cohort_id, 'status': enums.OrganizationUnitStatus.ACTIVE})
    if not cohort:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Cohort not found')

    return cohort


async def check_user_org_unit(user_id: str, org_unit_id: str, org_unit_type: enums.OrganizationUnitType, err_message: Optional[str] = None):
    user_org_unit = await core_service.read_one(
        Collections.USER_ORGANIZATION_SCOPE, data_filter={'assigned_to.entity_id': user_id, 'org_unit.unit_id': org_unit_id, 'org_unit.unit_type': org_unit_type}
    )

    if not user_org_unit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err_message if err_message else f'User not assigned to this {org_unit_type}')

    return user_org_unit


async def check_user_id_belongs_to_org(user_id: str, org_slug_id: str, user_type: enums.Role):
    exisiting_user_info = None
    if user_type == enums.Role.CLIENT:
        exisiting_user_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id, 'org_slug_id': org_slug_id})
    elif user_type == enums.Role.TALENT:
        exisiting_user_info = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id, 'org_slug_id': org_slug_id})
    if not exisiting_user_info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User info not found')

    return exisiting_user_info


async def check_current_user_has_corporate_role(user_id: str):
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})

    if not existing_user or 'app_roles' not in existing_user:
        return False

    app_roles = await core_service.read_many(Collections.APP_ROLES, data_filter={'_id': {'$in': existing_user['app_roles']}, 'name': enums.FlexternInvitationType.CORPORATE_ADMIN.value})

    return len(app_roles) > 0


async def check_org_unit_exists(org_unit_id: str, org_unit_type: enums.OrganizationUnitType):

    org_unit = await core_service.read_one(org_unit_type.value, data_filter={'_id': org_unit_id})

    if not org_unit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Organization unit not found')

    return org_unit


async def check_user_has_role(existing_user: dict[str, Any], role_to_check: enums.Role):
    """
    Check if a user has a specific app role.

    Args:
        existing_user: The user document retrieved from the database
        role_to_check: The role name to check for (e.g. 'CORPORATE_ADMIN')

    Returns:
        bool: True if the user has the specified role, False otherwise
    """
    # Return False if user has no app_roles
    if not existing_user.get('app_roles') or not existing_user['app_roles']:
        return False

    # Fetch the app roles assigned to the user
    app_roles = await core_service.read_many(Collections.APP_ROLES, data_filter={'_id': {'$in': existing_user['app_roles']}})

    # Check if any of the roles match the requested role name
    for app_role in app_roles:
        if app_role['name'] == role_to_check:
            return True

    return False


async def verify_flextern_talent_by_email(user_email: str) -> bool:
    flextern = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            '$or': [{'invitee.user_id': user_email}, {'invitee.email': user_email}],
            'is_deleted': False,
            'invitation_type': {'$in': [enums.FlexternInvitationType.FLEXTERN_TALENT, enums.FlexternInvitationType.FLEXTERN_PROJECT]},
        },
    )
    if flextern:
        return True
    return False


async def verify_flextern_talent(user_data: dict[str, Any]) -> bool:
    return user_data['is_flextern'] and user_data['user_type'] == enums.Role.TALENT


async def verify_flextern_client_by_email(user_email: str) -> bool:
    flextern = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            'invitee.user_id': user_email,
            'is_deleted': False,
            'invitation_type': {'$in': [enums.FlexternInvitationType.FLEXTERN_CLIENT, enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE]},
        },
    )
    if flextern:
        return flextern.get('invitation_type', True)
    return False


async def verify_flextern_client(user_data: dict[str, Any]) -> bool:
    return user_data['is_flextern'] and user_data['user_type'] == enums.Role.CLIENT
