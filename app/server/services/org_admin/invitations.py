from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.config import config
from app.server.models.client_info import ClientInfoCreateDBV2
from app.server.models.invitations import InvitedBy, OrgInvitee
from app.server.models.org_admin.invitations import OrganisaationInvitationCheck, OrganisationAdminInvitationCreateDB, OrganisationUserInvitationRequest
from app.server.models.org_admin.organization_scope import AssignedEntity, OrganizationUnit
from app.server.models.talent_info import FlexternTalentInfoDB
from app.server.services import validations
from app.server.services.auth_manager import create_org_user
from app.server.services.org_admin.organization_scope import AssignmentMap, create_user_org_assignments_bulk
from app.server.static import constants, enums, text_formatting
from app.server.static.collections import Collections
from app.server.utils import token_util
from app.server.utils.date_utils import get_current_timestamp
from app.server.utils.schema_util import ObjectId
from app.server.vendor import servicebus


async def check_current_user_has_corporate_role(user_id: str):
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})

    if not existing_user or 'app_roles' not in existing_user:
        return False

    app_roles = await core_service.read_many(Collections.APP_ROLES, data_filter={'_id': {'$in': existing_user['app_roles']}, 'name': enums.FlexternInvitationType.CORPORATE_ADMIN.value})

    return len(app_roles) > 0


async def _get_role_permissions_and_access_type(app_role: str) -> tuple[str, str]:
    """
    Get permissions HTML and access type for a given app role.

    Args:
        app_role (str): The app role name

    Returns:
        tuple[str, str]: A tuple containing (permissions_html, access_type)
    """
    role_info = await core_service.read_one(Collections.APP_ROLES, data_filter={'name': app_role, 'is_deleted': False})

    if not role_info:
        return '', app_role

    permissions = role_info.get('permission_labels', {}).get('permissions', [])
    permissions_html = '<ul style="margin: 0 0 0 20px; padding: 0; list-style-type: disc; color: #6c757d;">'

    for i, permission in enumerate(permissions):
        li_style = 'line-height: 1.4;' if i == len(permissions) - 1 else 'margin-bottom: 12px; line-height: 1.4;'

        if permission.get('description'):
            permissions_html += f'''
            <li style="{li_style}">
                <span style="font-weight: 500;">{permission.get('title', '')}</span>
                <span style="display: block; font-size: 12px; color: #838889; font-weight: 400;">{permission.get('description', '')}</span>
            </li>'''
        else:
            permissions_html += f'''
            <li style="{li_style} font-weight: 500;">{permission.get('title', '')}</li>'''

    permissions_html += '</ul>'

    access_type = role_info.get('permission_labels', {}).get('accessType', app_role)

    return permissions_html, access_type


async def _validate_org_invitation_request(params: OrganisationUserInvitationRequest, user_id: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """
        Validate the organisation invitation request.
    >>>>>>>> feat/invitation_base:app/server/services/org_admin/organisation_invitations.py

        Returns:
            tuple[dict[str, Any], dict[str, Any], dict[str, Any]]: A tuple containing the existing user, existing client, and existing organisation.
    """
    invitation_app_roles = {email_role.app_role for email_role in params.list_of_email_role}
    list_of_department_ids = [department_id for email_role in params.list_of_email_role for department_id in (email_role.list_of_department_id or [])]
    list_of_cohort_ids = [cohort_id for email_role in params.list_of_email_role for cohort_id in (email_role.list_of_cohort_id or [])]

    await validations.check_app_roles(invitation_app_roles)
    await validations.validate_existing_org_unit(list_of_department_ids, enums.OrganizationUnitType.DEPARTMENT)
    await validations.validate_existing_org_unit(list_of_cohort_ids, enums.OrganizationUnitType.COHORT)

    existing_client = await validations.check_client(user_id)
    existing_org = await validations.check_organisation(existing_client['org_slug_id'])
    existing_user = await validations.check_user(user_id)

    check_corporate_admin_or_not = await validations.check_current_user_has_corporate_role(existing_user['_id'])

    # if the user is not a corporate admin
    if not check_corporate_admin_or_not:
        # and the request body has corporate admin role then raise an error
        if enums.Role.CORPORATE_ADMIN in invitation_app_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Corporate admins can only be invited by corporate admins')
        # now check user is department admin then he/she can only invite user for their department only
        if not await validations.verify_department_ownership(existing_user['_id'], list_of_department_ids):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Department admin can only invite user for their department')
        if not await validations.verify_cohort_ownership(existing_user['_id'], list_of_cohort_ids):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Department admin can only invite user for cohorts of their own department')

    return existing_user, existing_client, existing_org


# pylint: disable=too-many-branches
# pylint: disable=too-many-locals
# pylint: disable=too-many-statements
async def invite_organisation_user(params: OrganisationUserInvitationRequest, user_id: str):
    """
    Invite a user to the organisation.

    Args:
        params (OrganisationUserInvitationRequest): The request body containing the list of email roles and bulk upload ID.
        user_id (str): The ID of the user sending the invitation.

    Returns:
        dict[str, Any]: A dictionary containing success message of invitation.
    """
    existing_user, existing_client, existing_org = await _validate_org_invitation_request(params, user_id)

    invitation_operations = []
    user_create_operations = []
    email_to_send_notifications = []

    email_operation_index_map = {}
    # now let's work on the logic to send the invitation
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            for index, email_role in enumerate(params.list_of_email_role):
                # check for a user who has already signed up
                existing_invitee_user = await validations.check_user_already_onboarded(email_role.email)

                # now check for a existing invitation that hasn't expired on this email if it does then raise an error
                await validations.check_active_organisation_invitation(email_role.email)

                # now create the invitation
                invitation_data = await _create_and_prepare_invitation(email_role.model_dump(), existing_client['org_slug_id'], user_id, existing_invitee_user, email_role.bulk_upload_id)

                invitation_operations.append(
                    core_service.update_query(
                        data_filter={'invitee.email': email_role.email, 'org_slug_id': existing_client['org_slug_id']}, update={'$set': invitation_data.model_dump(exclude_none=True)}, upsert=True
                    )
                )
                email_operation_index_map[email_role.email] = index
                user_create_operations.append(
                    await create_org_user(
                        email=email_role.email,
                        user_type=enums.Role.TALENT if email_role.app_role == enums.Role.FLEXTERN_TALENT else enums.Role.CLIENT,
                        app_access_role=email_role.app_role,
                        email_verified=False,
                    )
                )
                department_names, cohort_names = [], []
                if email_role.list_of_cohort_id:
                    cohorts = await core_service.read_many(Collections.COHORT, data_filter={'_id': {'$in': email_role.list_of_cohort_id}})
                    cohort_names = [cohort['name'] for cohort in cohorts]

                    # Always use cohort's department when cohorts are provided
                    if cohorts:
                        cohort_department_ids = [cohort['department_id'] for cohort in cohorts]
                        cohort_departments = await core_service.read_many(Collections.DEPARTMENT, data_filter={'_id': {'$in': cohort_department_ids}})
                        department_names.extend([dept.get('department_name') if not dept.get('department_identifier') else dept.get('department_identifier') for dept in cohort_departments])

                # Only use direct department assignment if no cohorts are provided
                elif email_role.list_of_department_id:
                    departments = await core_service.read_many(Collections.DEPARTMENT, data_filter={'_id': {'$in': email_role.list_of_department_id}})
                    department_names = [department.get('department_name') if not department.get('department_identifier') else department.get('department_identifier') for department in departments]

                invitation_data_dump = invitation_data.model_dump(exclude_none=True)
                name = existing_client['first_name'] + ' ' + existing_client['last_name']
                cta_url = (
                    f"{config.FLEXTERN_URL}/auth/flextern/register?invitation_token={invitation_data_dump['invitee']['token']}"
                    if email_role.app_role in [enums.Role.PROJECT_ADVISOR, enums.Role.FLEXTERN_TALENT]
                    else f"{config.ORG_ADMIN_URL}/auth/signup?invitation_token={invitation_data_dump['invitee']['token']}"
                )

                permissions_html, access_type = await _get_role_permissions_and_access_type(email_role.app_role)

                if email_role.app_role == enums.Role.FLEXTERN_TALENT:
                    notification_type = 'FLEXTERN_INVITATION_V2'
                    template_keys = ['department_name', 'cohort_name', 'name', 'company_name', 'cta_url']
                else:
                    notification_type = 'ROLE_BASED_INVITATION'
                    template_keys = ['sender_name', 'permissions', 'user_type', 'name', 'company_name', 'department_name', 'cohort_name', 'cta_url']

                email_to_send_notifications.append(
                    {
                        'notification_type': notification_type,
                        'from_entity_id': user_id,
                        'to_entity_emails': [email_role.email],
                        'template_keys': template_keys,
                        'metadata': {
                            'user_type': access_type if email_role.app_role != enums.Role.FLEXTERN_TALENT else text_formatting.role_to_text[email_role.app_role],
                            'sender_name': name,
                            'name': name,
                            'company_name': existing_org['company_name'],
                            'invitation_token': invitation_data_dump['invitee']['token'],
                            'department_name': department_names[0] if department_names else '',
                            'cohort_name': cohort_names[0] if cohort_names else '',
                            'cta_url': cta_url,
                            'permissions': permissions_html,
                        },
                    }
                )

            if invitation_operations:
                await core_service.bulk_write(Collections.FLEXTERN_INVITATION, invitation_operations, session=session)
            if user_create_operations:
                created_users = await core_service.bulk_write(Collections.USERS, user_create_operations, session=session)

                created_user_id_map = created_users.upserted_ids
                user_org_assignments: dict[tuple[str, str], AssignmentMap] = {}

                client_info_create_operations: list[dict[str, Any]] = []
                talent_info_create_operations: list[dict[str, Any]] = []

                for index, email_role in enumerate(params.list_of_email_role):
                    created_user_id = created_user_id_map.get(email_operation_index_map[email_role.email])
                    if not created_user_id:
                        continue  # Skip if the user already exists as their org unit would have been created already along with client/talent info
                    created_entity_type = enums.Role.TALENT if email_role.app_role == enums.Role.FLEXTERN_TALENT else enums.Role.CLIENT
                    if email_role.list_of_department_id:
                        user_org_assignments[(created_entity_type, created_user_id)] = {
                            'assigned_to': AssignedEntity(entity_id=created_user_id, entity_type=created_entity_type),
                            'org_units': [OrganizationUnit(unit_type=enums.OrganizationUnitType.DEPARTMENT.value, unit_id=department_id) for department_id in email_role.list_of_department_id],
                            'assigned_by': AssignedEntity(entity_id=user_id, entity_type=existing_user['user_type']),
                            'org_slug_id': existing_client['org_slug_id'],
                        }
                    if email_role.list_of_cohort_id:
                        user_org_assignments[(created_entity_type, created_user_id)] = {
                            'assigned_to': AssignedEntity(entity_id=created_user_id, entity_type=created_entity_type),
                            'org_units': [OrganizationUnit(unit_type=enums.OrganizationUnitType.COHORT.value, unit_id=cohort_id) for cohort_id in email_role.list_of_cohort_id],
                            'assigned_by': AssignedEntity(entity_id=user_id, entity_type=existing_user['user_type']),
                            'org_slug_id': existing_client['org_slug_id'],
                        }
                    if email_role.app_role == enums.Role.FLEXTERN_TALENT:
                        if email_role.first_name or email_role.last_name:
                            talent_info = FlexternTalentInfoDB(user_id=created_user_id, first_name=email_role.first_name, last_name=email_role.last_name, org_slug_id=existing_client['org_slug_id'])
                            talent_info_dump = talent_info.model_dump(exclude_none=True)
                            talent_info_create_operations.append(core_service.update_query(data_filter={'user_id': created_user_id}, update={'$set': talent_info_dump}, upsert=True))
                    else:
                        if email_role.first_name or email_role.last_name:
                            client_info = ClientInfoCreateDBV2(user_id=created_user_id, first_name=email_role.first_name, last_name=email_role.last_name, org_slug_id=existing_client['org_slug_id'])
                            client_info_dump = client_info.model_dump(exclude_none=True)
                            client_info_create_operations.append(core_service.update_query(data_filter={'user_id': created_user_id}, update={'$set': client_info_dump}, upsert=True))

                if user_org_assignments:
                    await create_user_org_assignments_bulk(user_org_assignments, session=session)
                if client_info_create_operations:
                    await core_service.bulk_write(Collections.CLIENT_INFO, client_info_create_operations, session=session)
                if talent_info_create_operations:
                    await core_service.bulk_write(Collections.TALENT_INFO, talent_info_create_operations, session=session)

            await servicebus.send_event_to_bus(email_to_send_notifications, config.AZURE_NOTIFICATION_TOPIC)

    return {'message': 'Invitations sent successfully'}


async def resend_organisation_user_invitation(invitation_user_id: str, client_user_id: str):
    existing_client = await validations.check_client(client_user_id)
    existing_user = await validations.check_user(invitation_user_id)
    existing_org = await validations.check_organisation(existing_client['org_slug_id'])

    # resend will only work if the user hasn't signed up to the platform and the invitation has expired
    if existing_user['checkpoint'] in [enums.Checkpoint.ACCOUNT_DETAILS, enums.Checkpoint.PROFILE_DETAILS, enums.Checkpoint.COMPLETE]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User has already signed up to the platform')

    # now check for the invitation has expired or not

    existing_invitation = await validations.check_active_organisation_invitation(existing_user['email'])

    if not existing_invitation:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User does not have a valid invitation')

    # now send the invitation since the user hasn't signed up to the platform and the invitation has expired
    invitation_data = await _create_and_prepare_invitation(
        {
            'email': existing_invitation['invitee']['email'],
            'app_role': existing_invitation['invitation_type'],
            'list_of_department_id': existing_invitation['invitee'].get('list_of_department_id'),
            'list_of_cohort_id': existing_invitation['invitee'].get('list_of_cohort_id'),
        },
        existing_client['org_slug_id'],
        client_user_id,
        existing_user,
        existing_invitation.get('bulk_upload_id'),
    )
    name = existing_client['first_name'] + ' ' + existing_client['last_name']
    department_names, cohort_names = [], []
    if existing_invitation['invitee'].get('list_of_department_id'):
        departments = await core_service.read_many(Collections.DEPARTMENT, data_filter={'_id': {'$in': existing_invitation['invitee']['list_of_department_id']}})
        department_names = [department.get('department_name') if not department.get('department_identifier') else department.get('department_identifier') for department in departments]
    if existing_invitation['invitee'].get('list_of_cohort_id'):
        cohorts = await core_service.read_many(Collections.COHORT, data_filter={'_id': {'$in': existing_invitation['invitee']['list_of_cohort_id']}})
        cohort_names = [cohort['name'] for cohort in cohorts]
    invitation_data_dump = invitation_data.model_dump(exclude_none=True)
    cta_url = (
        f"{config.FLEXTERN_URL}/auth/flextern/register?invitation_token={invitation_data_dump['invitee']['token']}"
        if existing_invitation['invitation_type'] in [enums.Role.PROJECT_ADVISOR, enums.Role.FLEXTERN_TALENT]
        else f"{config.ORG_ADMIN_URL}/auth/signup?invitation_token={invitation_data_dump['invitee']['token']}"
    )
    await core_service.update_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': existing_user['email']}, update={'$set': invitation_data.model_dump(exclude_none=True)})

    # Get permissions for non-flextern roles
    permissions_html, access_type = await _get_role_permissions_and_access_type(existing_invitation['invitation_type'])

    if existing_invitation['invitation_type'] == enums.Role.FLEXTERN_TALENT:
        notification_type = 'FLEXTERN_INVITATION_V2'
        template_keys = ['department_name', 'cohort_name', 'name', 'company_name', 'cta_url']
    else:
        notification_type = 'ROLE_BASED_INVITATION'
        template_keys = ['sender_name', 'permissions', 'user_type', 'name', 'company_name', 'department_name', 'cohort_name', 'cta_url']

    notification_data = {
        'notification_type': notification_type,
        'to_entity_emails': [invitation_data_dump['invitee']['email']],
        'template_keys': template_keys,
        'metadata': {
            'user_type': access_type if existing_invitation['invitation_type'] != enums.Role.FLEXTERN_TALENT else text_formatting.role_to_text[existing_invitation['invitation_type']],
            'sender_name': name,
            'name': name,
            'company_name': existing_org['company_name'],
            'invitation_token': invitation_data_dump['invitee']['token'],
            'department_name': department_names[0] if department_names else '',
            'cohort_name': cohort_names[0] if cohort_names else '',
            'cta_url': cta_url,
            'permissions': permissions_html,
        },
    }

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)

    return {'message': 'Invitation resent successfully'}


async def check_organisation_admin_invitation(params: OrganisaationInvitationCheck, user_id: str):
    existing_client = await validations.check_client(user_id)
    await validations.check_organisation(existing_client['org_slug_id'])

    existing_invitation = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': params.email})

    if existing_invitation:
        invitation_type = existing_invitation['invitation_type']
        if user_id == existing_invitation['invited_by']['user_id'] and get_current_timestamp() < existing_invitation['invitee']['token_expiry']:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'You have invited this user for {invitation_type.lower()} role')
        # check the invitation has expired or not
        if get_current_timestamp() < existing_invitation['invitee']['token_expiry']:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='This user email was already invited to this org')

    return {'message': 'No Invitation to this email or invitation expired'}


async def _create_and_prepare_invitation(email_role: dict[str, Any], org_slug_id: str, token_user_id: str, existing_user: dict[str, Any], bulk_upload_id: Optional[ObjectId] = None):
    """Helper function to create JWT token and prepare invitation data."""
    invitation_token, expiration_time = token_util.create_jwt_token(
        {
            'invitation_by_user_id': token_user_id,
            'email_invited': email_role.get('email'),
            'invitation_type': email_role.get('app_role'),
            'user_type': enums.Role.TALENT if email_role.get('app_role') == enums.Role.FLEXTERN_TALENT else enums.Role.CLIENT,
        },
        expires_delta=timedelta(days=constants.FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS),
    )

    invitee = OrgInvitee(
        entity=enums.Entity.TALENT if email_role.get('app_role') == enums.Role.FLEXTERN_TALENT else enums.Entity.CLIENT,
        email=email_role.get('email'),
        token=invitation_token,
        token_expiry=expiration_time,
        app_role=email_role.get('app_role'),
        list_of_department_id=email_role.get('list_of_department_id'),
        list_of_cohort_id=email_role.get('list_of_cohort_id'),
    )

    if existing_user:
        invitee.user_id = existing_user['_id']
        invitee.email = existing_user['email']

    invited_by = InvitedBy(entity=enums.Entity.CLIENT, user_id=token_user_id)

    invitation_data = OrganisationAdminInvitationCreateDB(
        user_status=enums.UserStatus.UNREGISTERED, invited_by=invited_by, invitee=invitee, invitation_type=email_role.get('app_role'), org_slug_id=org_slug_id, bulk_upload_id=bulk_upload_id
    )

    return invitation_data
