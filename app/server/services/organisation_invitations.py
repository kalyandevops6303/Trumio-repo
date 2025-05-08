from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.config import config
from app.server.models.client_info import ClientInfoCreateDBV2
from app.server.models.invitations import InvitedBy, OrgInvitee
from app.server.models.organisation_invitations import OrganisaationInvitationCheck, OrganisationAdminInvitationCreateDB, OrganisationUserInvitationRequest
from app.server.models.organization_scope import AssignedEntity, OrganizationUnit
from app.server.models.talent_info import FlexternTalentInfoDB
from app.server.services import validations
from app.server.services.auth_manager import create_org_user
from app.server.services.organization_scope import create_user_org_assignments_bulk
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


# pylint: disable=too-many-branches
# pylint: disable=too-many-locals
# pylint: disable=too-many-statements
async def invite_organisation_user(params: OrganisationUserInvitationRequest, _token):
    invitation_app_roles = {email_role.app_role for email_role in params.list_of_email_role}
    list_of_department_ids = []
    for email_role in params.list_of_email_role:
        if email_role.list_of_department_id:
            list_of_department_ids.extend(email_role.list_of_department_id)
    set_of_department_ids = set(list_of_department_ids)
    await validations.check_app_roles(invitation_app_roles)
    await validations.check_active_department(set_of_department_ids)

    existing_client = await validations.check_client(_token['user_id'])
    existing_org = await validations.check_organisation(existing_client['org_slug_id'])
    existing_user = await validations.check_user(_token['user_id'])

    check_corporate_admin_or_not = await check_current_user_has_corporate_role(existing_user['_id'])

    # if the user is not a corporate admin
    if not check_corporate_admin_or_not:
        # and the request body has corporate admin role then raise an error
        if await validations.check_corporate_admin_role_in_body(list(invitation_app_roles)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='You are not a corporate admin you are not able to invite corporate admin')
        # now check user is department admin then he/she can only invite user for their department only
        if not await validations.check_own_department_or_not_in_body(existing_user['_id'], list_of_department_ids):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='You are a department admin you should only invite user for your department')

    invitation_operations = []
    user_create_operations = []
    email_to_send_notifications = []
    # now let's work on the logic to send the invitation
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            for email_role in params.list_of_email_role:
                # check for a user who has already signed up
                existing_invitee_user = await validations.check_user_already_onboarded(email_role.email)

                # now check for a existing invitation that hasn't expired on this email if it does then raise an error

                await validations.check_active_organisation_invitation(email_role.email)

                # now create the invitation
                invitation_data = await _create_and_prepare_invitation(email_role, existing_client['org_slug_id'], _token['user_id'], existing_invitee_user, params.bulk_upload_id)

                invitation_operations.append(
                    core_service.update_query(
                        data_filter={'invitee.email': email_role.email, 'org_slug_id': existing_client['org_slug_id']}, update={'$set': invitation_data.model_dump(exclude_none=True)}, upsert=True
                    )
                )

                user_create_operations.append(
                    await create_org_user(
                        email=email_role.email,
                        user_type=enums.Role.TALENT if email_role.app_role == enums.Role.FLEXTERN_TALENT else enums.Role.CLIENT,
                        app_access_role=email_role.app_role,
                        list_of_department_id=email_role.list_of_department_id,
                        checkpoint=enums.Checkpoint.MOBILE_VERIFICATION,
                        is_flextern=True,
                        email_verified=False,
                    )
                )
                if email_role.list_of_department_id:
                    departments = await core_service.read_many(Collections.DEPARTMENT, data_filter={'_id': {'$in': email_role.list_of_department_id}})
                    department_names = [department['department_identifier'] for department in departments]
                else:
                    department_names = []
                invitation_data_dump = invitation_data.model_dump(exclude_none=True)
                name = existing_client['first_name'] + ' ' + existing_client['last_name']
                email_to_send_notifications.append(
                    {
                        'notification_type': 'FLEXTERN_INVITATION' if email_role.app_role == enums.Role.FLEXTERN_TALENT else 'ORG_INVITATION',
                        'to_entity_emails': [email_role.email],
                        'template_keys': ['department_name', 'user_type', 'name', 'company_name'],
                        'metadata': {
                            'user_type': text_formatting.role_to_text[email_role.app_role],
                            'name': name,
                            'company_name': existing_org['company_name'],
                            'invitation_token': invitation_data_dump['invitee']['token'],
                            'department_name': department_names[0] if department_names else '',
                        },
                    }
                )

            await servicebus.send_event_to_bus(email_to_send_notifications, config.AZURE_NOTIFICATION_TOPIC)
            if invitation_operations:
                await core_service.bulk_write(Collections.FLEXTERN_INVITATION, invitation_operations, session=session)
            if user_create_operations:
                await core_service.bulk_write(Collections.USERS, user_create_operations, session=session)

    created_user_ids = await core_service.read_many(Collections.USERS, data_filter={'email': {'$in': [email_role.email for email_role in params.list_of_email_role]}})
    email_to_user_map = {user['email']: user for user in created_user_ids}
    user_org_assignments: dict[tuple[str, str], dict[str, Any]] = {}
    for email_role in params.list_of_email_role:
        if email_role.list_of_department_id:
            user_org_assignments[(email_to_user_map[email_role.email]['user_type'], email_to_user_map[email_role.email]['_id'])] = {
                'assigned_to': AssignedEntity(entity_id=email_to_user_map[email_role.email]['_id'], entity_type=email_to_user_map[email_role.email]['user_type']),
                'org_units': [OrganizationUnit(unit_type='department', unit_id=department_id) for department_id in email_role.list_of_department_id],
                'assigned_by': AssignedEntity(entity_id=_token['user_id'], entity_type=_token['user_type']),
                'org_slug_id': existing_client['org_slug_id'],
            }

    if user_org_assignments:
        await create_user_org_assignments_bulk(user_org_assignments)

    client_info_queries: list[dict[str, Any]] = []
    talent_info_queries: list[dict[str, Any]] = []

    for email_role in params.list_of_email_role:
        if email_role.app_role == enums.Role.FLEXTERN_TALENT:
            if email_role.first_name or email_role.last_name:
                talent_info = FlexternTalentInfoDB(
                    user_id=email_to_user_map[email_role.email]['_id'], first_name=email_role.first_name, last_name=email_role.last_name, org_slug_id=existing_client['org_slug_id']
                )
                talent_info_dump = talent_info.model_dump(exclude_none=True)
                talent_info_queries.append(core_service.update_query(data_filter={'user_id': email_to_user_map[email_role.email]['_id']}, update={'$set': talent_info_dump}, upsert=True))
        else:
            if email_role.first_name or email_role.last_name:
                client_info = ClientInfoCreateDBV2(
                    user_id=email_to_user_map[email_role.email]['_id'], first_name=email_role.first_name, last_name=email_role.last_name, org_slug_id=existing_client['org_slug_id']
                )
                client_info_dump = client_info.model_dump(exclude_none=True)
                client_info_queries.append(core_service.update_query(data_filter={'user_id': email_to_user_map[email_role.email]['_id']}, update={'$set': client_info_dump}, upsert=True))

    if client_info_queries:
        await core_service.bulk_write(Collections.CLIENT_INFO, client_info_queries, session=session)
    if talent_info_queries:
        await core_service.bulk_write(Collections.TALENT_INFO, talent_info_queries, session=session)

    return {'message': 'Invitations sent successfully'}


async def resend_organisation_user_invitation(user_id: str, _token):
    existing_client = await validations.check_client(_token['user_id'])
    existing_user = await validations.check_user(user_id)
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
        {'email': existing_invitation['invitee']['email'], 'app_role': existing_invitation['invitation_type'], 'list_of_department_id': existing_invitation['invitee']['list_of_department_id']},
        existing_client['org_slug_id'],
        _token['user_id'],
        existing_user,
        existing_invitation.get('bulk_upload_id'),
    )
    name = existing_client['first_name'] + existing_client['last_name']

    await core_service.update_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': existing_user['email']}, update={'$set': invitation_data.model_dump(exclude_none=True)})

    notification_data = {
        'notification_type': 'FLEXTERN_INVITATION' if existing_user['user_type'] == enums.Role.TALENT else 'ORG_INVITATION',
        'to_entity_emails': [invitation_data['invitee']['email']],
        'metadata': {'user_type': invitation_data['invitation_type'], 'name': name, 'company_name': existing_org['company_name']},
    }

    await servicebus.send_event_to_bus([notification_data], config.AZURE_NOTIFICATION_TOPIC)

    return {'message': 'Invitation resent successfully'}


async def check_organisation_admin_invitation(params: OrganisaationInvitationCheck, _token):
    existing_client = await validations.check_client(_token['user_id'])
    await validations.check_organisation(existing_client['org_slug_id'])

    existing_invitation = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': params.email})

    if existing_invitation:
        invitation_type = existing_invitation['invitation_type']
        if _token['user_id'] == existing_invitation['invited_by']['user_id'] and get_current_timestamp() < existing_invitation['invitee']['token_expiry']:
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
            'email_invited': email_role.email,
            'invitation_type': email_role.app_role,
            'user_type': enums.Role.TALENT if email_role.app_role == enums.Role.TALENT else enums.Role.CLIENT,
        },
        expires_delta=timedelta(days=constants.FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS),
    )

    if existing_user:
        invitee = OrgInvitee(
            entity=enums.Entity.TALENT if email_role.app_role == enums.Role.TALENT else enums.Entity.CLIENT,
            user_id=existing_user['_id'],
            token=invitation_token,
            token_expiry=expiration_time,
            email=existing_user['email'],
            app_role=email_role.app_role,
            list_of_department_id=email_role.list_of_department_id,
        )
    else:
        invitee = OrgInvitee(
            entity=enums.Entity.CLIENT if email_role.app_role != enums.Role.TALENT else enums.Entity.TALENT,
            email=email_role.email,
            token=invitation_token,
            token_expiry=expiration_time,
            app_role=email_role.app_role,
            list_of_department_id=email_role.list_of_department_id,
        )

    invited_by = InvitedBy(entity=enums.Entity.CLIENT, user_id=token_user_id)

    invitation_data = OrganisationAdminInvitationCreateDB(
        user_status=enums.UserStatus.UNREGISTERED, invited_by=invited_by, invitee=invitee, invitation_type=email_role.app_role, org_slug_id=org_slug_id, bulk_upload_id=bulk_upload_id
    )

    return invitation_data
