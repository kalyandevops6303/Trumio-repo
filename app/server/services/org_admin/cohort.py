from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, status

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.models.cohort import CohortAndProjectAssignmentRequest, CohortCreateDB, CohortCreateRequest, CohortCreationAndInvitationRequest
from app.server.models.org_admin.invitations import EmailRole, OrganisationUserInvitationRequest
from app.server.models.org_admin.organization_scope import AssignedEntity, OrganizationUnit
from app.server.services import validations
from app.server.services.org_admin.aggregation import (
    get_cohort_details_aggregation_query,
    get_cohort_list_aggregation_query,
    get_cohort_project_list_aggregation_query,
    get_cohort_projects_aggregation_query,
    get_department_scope_aggregation_query,
)
from app.server.services.org_admin.invitations import _get_role_permissions_and_access_type, invite_organisation_user
from app.server.services.org_admin.organization_scope import create_user_org_assignments_bulk
from app.server.static import constants, enums
from app.server.static.collections import Collections
from app.server.utils import date_utils
from app.server.vendor import servicebus, storage


async def _validate_cohort_data(create_requests: list[CohortCreateDB], user_id: str) -> list[CohortCreateDB]:
    """
    Validates the cohort data against the database.

    Raises:
        HTTPException: If the cohort data is invalid.
    """
    existing_client = await validations.check_client_with_app_roles(user_id)
    cohort_name_to_department_id = {create_request.name: create_request.department_id for create_request in create_requests}
    existing_cohorts = await core_service.read_many(Collections.COHORT, {'name': {'$in': list(cohort_name_to_department_id.keys())}})
    for existing_cohort in existing_cohorts:
        if existing_cohort['department_id'] == cohort_name_to_department_id[existing_cohort['name']]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Cohort with name {existing_cohort["name"]} already exists with same department')

    skill_ids = {skill_id for create_request in create_requests for skill_id in create_request.skills}
    existing_skills = await core_service.read_many(Collections.SKILLS, {'_id': {'$in': list(skill_ids)}})
    if len(existing_skills) != len(skill_ids):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Skill(s) with id {skill_ids - {skill["_id"] for skill in existing_skills}} not found')

    assessment_ids = {create_request.pre_assessment for create_request in create_requests} | {create_request.post_assessment for create_request in create_requests}
    existing_assessments = await core_service.read_many(Collections.ASSESSMENTS, {'_id': {'$in': list(assessment_ids)}})
    if len(existing_assessments) != len(assessment_ids):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Assessment(s) with id {assessment_ids - {assessment["_id"] for assessment in existing_assessments}} not found')

    department_ids = {create_request.department_id for create_request in create_requests}
    existing_departments = await core_service.read_many(Collections.DEPARTMENT, {'_id': {'$in': list(department_ids)}})
    if len(existing_departments) != len(department_ids):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Department(s) with id {department_ids - {department["_id"] for department in existing_departments}} not found')

    if enums.Role.CORPORATE_ADMIN in existing_client['app_roles']:
        return create_requests

    user_department_assignments = await core_service.read_many(
        Collections.USER_ORGANIZATION_SCOPE,
        {
            'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT,
            'org_unit.unit_id': {'$in': list(department_ids)},
            'is_deleted': False,
            'status': enums.OrganizationUnitStatus.ACTIVE,
            'assigned_to.entity_id': user_id,
        },
    )
    assigned_department_ids = {user_department_assignment['org_unit']['unit_id'] for user_department_assignment in user_department_assignments}
    if not department_ids.issubset(assigned_department_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=f'Department(s) with id {department_ids - assigned_department_ids} not found or user does not have access to all the departments'
        )
    return create_requests


async def _create_cohorts(create_requests: list[CohortCreateDB], user_id: str) -> list[str]:
    """
    Creates cohorts from the given requests.

    Args:
        create_requests (list[CohortCreateDB]): The list of cohort creation requests.

    Returns:
        list[str]: The list of created cohort ids.

    Raises:
        HTTPException: If the cohort creation fails.
    """
    create_requests = await _validate_cohort_data(create_requests, user_id)
    create_cohort_objects = [CohortCreateDB(**create_request.model_dump()).model_dump(exclude_none=True) for create_request in create_requests]

    cohort_ids = await core_service.create_many(Collections.COHORT, create_cohort_objects)
    return cohort_ids.get('ids', [])


async def _validate_users_for_cohort_assignment(existing_user_ids: list[str]):
    users_aggregate_query: list[dict[str, Any]] = [
        {'$match': {'_id': {'$in': existing_user_ids}, 'is_deleted': False}},
        {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'app_roles', 'foreignField': '_id', 'as': 'app_roles_details'}},
        {'$unwind': {'path': '$app_roles_details', 'preserveNullAndEmptyArrays': True}},
        {'$match': {'app_roles_details.name': {'$in': [enums.Role.PROJECT_ADVISOR, enums.Role.FLEXTERN_TALENT]}}},
    ]
    existing_users = await core_service.query_read_all(Collections.USERS, users_aggregate_query)
    existing_user_ids_db = {user['_id'] for user in existing_users}
    if existing_user_ids_db != set(existing_user_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'User(s) with id {set(existing_user_ids) - existing_user_ids_db} not found or not eligible for cohort assignment. Only Project Advisors and Flextern Talents are eligible.',
        )
    return existing_users


async def _validate_client_cohort_access(existing_client: dict[str, Any], cohort_ids: list[str]):
    if enums.Role.CORPORATE_ADMIN in existing_client['app_roles']:
        return True
    existing_cohorts = await core_service.read_many(Collections.COHORT, {'_id': {'$in': cohort_ids}})
    if len(existing_cohorts) != len(set(cohort_ids)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Cohort(s) with id {set(cohort_ids) - {cohort["_id"] for cohort in existing_cohorts}} not found')
    cohort_department_ids = {cohort['department_id'] for cohort in existing_cohorts}
    user_org_department_scopes = await core_service.read_many(
        Collections.USER_ORGANIZATION_SCOPE,
        {
            'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT,
            'org_unit.unit_id': {'$in': list(cohort_department_ids)},
            'assigned_to.entity_id': existing_client['user_id'],
            'is_deleted': False,
            'status': enums.OrganizationUnitStatus.ACTIVE,
        },
    )
    user_org_department_ids = {user_org_scope['org_unit']['unit_id'] for user_org_scope in user_org_department_scopes}
    if not cohort_department_ids.issubset(user_org_department_ids):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Client does not have access to all the cohorts. Please check the cohorts and try again.')
    return True


async def cohort_creation_and_invitation(request: CohortCreationAndInvitationRequest, user_id: str):
    """
    Creates cohorts and invites users to them.

    Args:
        request (CohortCreationAndInvitationRequest): The request containing cohort creation and invitation details.
        user_id (str): The ID of the user performing the action.

    Raises:
        HTTPException: If the cohort creation or invitation fails.
    """
    try:
        newly_created_cohort_ids = []
        existing_client = await validations.check_client_with_app_roles(user_id)
        cohorts_to_create = [
            CohortCreateDB(**cohort.model_dump(), created_by={'entity_type': enums.Role.CLIENT, 'entity_id': existing_client['user_id']}, org_slug_id=existing_client['org_slug_id'])
            for cohort in request.cohort_list
            if isinstance(cohort, CohortCreateRequest)
        ]
        newly_created_cohort_ids = await _create_cohorts(cohorts_to_create, user_id) if cohorts_to_create else []

        if not request.list_of_email_role and not request.user_ids_to_assign:
            return {'message': 'Cohorts created successfully'}

        cohorts_to_invite = [cohort for cohort in request.cohort_list if not isinstance(cohort, CohortCreateRequest)] + newly_created_cohort_ids
        await _validate_client_cohort_access(existing_client, cohorts_to_invite)

        if request.user_ids_to_assign:
            existing_users = await _validate_users_for_cohort_assignment(request.user_ids_to_assign)
            await create_user_org_assignments_bulk(
                {
                    (existing_user['user_type'], existing_user['_id']): {
                        'assigned_to': AssignedEntity(entity_type=existing_user['user_type'], entity_id=existing_user['_id']),
                        'org_units': [OrganizationUnit(unit_type=enums.OrganizationUnitType.COHORT, unit_id=cohort_id) for cohort_id in cohorts_to_invite],
                        'assigned_by': AssignedEntity(entity_type=enums.Role.CLIENT, entity_id=existing_client['_id']),
                        'org_slug_id': existing_client['org_slug_id'],
                    }
                    for existing_user in existing_users
                }
            )
        if not request.list_of_email_role:
            return {'message': 'Cohorts created successfully'}

        organisation_invitation_request = OrganisationUserInvitationRequest(
            list_of_email_role=[
                EmailRole(email=email_role.email, app_role=email_role.app_role, list_of_cohort_id=cohorts_to_invite, bulk_upload_id=email_role.bulk_upload_id)
                for email_role in request.list_of_email_role
            ]
        )

        await invite_organisation_user(organisation_invitation_request, user_id)
    except HTTPException as e:
        if newly_created_cohort_ids:
            await core_service.update_many(Collections.COHORT, {'_id': {'$in': newly_created_cohort_ids}}, {'$set': {'is_deleted': True}})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail) from e
    except Exception as e:
        if newly_created_cohort_ids:
            await core_service.update_many(Collections.COHORT, {'_id': {'$in': newly_created_cohort_ids}}, {'$set': {'is_deleted': False}})
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)) from e
    return {'message': 'Cohorts created and users invited successfully'}


async def get_cohorts_list(user_id: str, department_id: Optional[str] = None, cohort_status: enums.CohortStatus = enums.CohortStatus.ACTIVE, page: int = 1, page_size: int = 10):
    existing_client = await validations.check_client_with_app_roles(user_id)
    aggregation_query: list[dict[str, Any]] = [{'$match': {'org_slug_id': existing_client['org_slug_id']}}]

    if enums.Role.DEPARTMENT_ADMIN in existing_client['app_roles']:
        aggregation_query.extend(get_department_scope_aggregation_query(user_id))
    current_timestamp = date_utils.get_current_timestamp()
    cohort_status_list = [enums.CohortStatus.ACTIVE, enums.CohortStatus.INACTIVE] if cohort_status == enums.CohortStatus.ACTIVE else [cohort_status]
    await core_service.update_many(
        Collections.COHORT, data_filter={'end_date': {'$lte': current_timestamp}, 'status': enums.CohortStatus.ACTIVE}, update={'$set': {'status': enums.CohortStatus.COMPLETED}}
    )

    aggregation_query.extend(get_cohort_list_aggregation_query(current_timestamp, cohort_status_list))
    if department_id:
        aggregation_query.extend([{'$match': {'department._id': department_id}}])
    cohorts = await core_service.query_read(Collections.COHORT, aggregation_query, paging_data=True, page=page, page_size=page_size)
    return cohorts


async def toggle_cohort_status(cohort_id: str, user_id: str):
    existing_client = await validations.check_client_with_app_roles(user_id)
    existing_cohort = await core_service.read_one(Collections.COHORT, {'_id': cohort_id})
    if not existing_cohort:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Cohort with id {cohort_id} not found')
    if enums.Role.DEPARTMENT_ADMIN in existing_client['app_roles']:
        user_org_department_scopes = await core_service.read_many(
            Collections.USER_ORGANIZATION_SCOPE,
            {'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT, 'assigned_to.entity_id': existing_client['user_id'], 'is_deleted': False, 'status': enums.OrganizationUnitStatus.ACTIVE},
        )
        user_org_department_ids = {user_org_scope['org_unit']['unit_id'] for user_org_scope in user_org_department_scopes}
        if existing_cohort['department_id'] not in user_org_department_ids:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Client does not have access to this cohort')
    current_timestamp = date_utils.get_current_timestamp()
    if (existing_cohort['end_date'] < current_timestamp and existing_cohort['status'] == enums.CohortStatus.ACTIVE) or existing_cohort['status'] == enums.CohortStatus.COMPLETED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Cannot toggle status of a completed cohort')
    await core_service.update_one(
        Collections.COHORT, record_id=cohort_id, update={'$set': {'status': enums.CohortStatus.INACTIVE if existing_cohort['status'] == enums.CohortStatus.ACTIVE else enums.CohortStatus.ACTIVE}}
    )
    return {'message': 'Cohort status toggled successfully'}


async def get_cohort_assessments_dropdown_data(page: int = 1, page_size: int = 10):
    assessments_aggregation_query: list[dict[str, Any]] = [{'$match': {'is_deleted': False}}]
    assessments = await core_service.query_read(Collections.ASSESSMENTS, assessments_aggregation_query, paging_data=True, page=page, page_size=page_size)
    return assessments


async def get_cohort_projects_list(cohort_id: str, user_id: str, page: int = 1, page_size: int = 10):
    await validations.validate_client_cohort_access(user_id, cohort_id)
    current_timestamp = date_utils.get_current_timestamp()
    cohort_projects_aggregation_query = get_cohort_projects_aggregation_query(cohort_id, current_timestamp)
    cohort_projects = await core_service.query_read(Collections.FLEXTERN_PROJECTS, cohort_projects_aggregation_query, paging_data=True, page=page, page_size=page_size)
    return cohort_projects


async def _validate_cohort_project_assignment_users(user_ids: list[str]) -> list[dict[str, Any]]:
    # Verify if all the user ids of project advisors
    existing_users_aggregate_query: list[dict[str, Any]] = [
        {'$match': {'user_id': {'$in': user_ids}, 'is_deleted': False}},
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
        {'$match': {'app_roles.name': enums.Role.PROJECT_ADVISOR}},
    ]
    existing_users = await core_service.query_read_all(Collections.CLIENT_INFO, existing_users_aggregate_query)
    existing_user_ids = {user['user_id'] for user in existing_users}
    if not set(user_ids).issubset(existing_user_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'User(s) with id {set(user_ids) - existing_user_ids} not found or not eligible for cohort project assignment. Only Project Advisors are eligible.',
        )
    return existing_users


async def _validate_projects(project_ids: Optional[list[str]]) -> list[dict[str, Any]]:
    if not project_ids:
        return []
    existing_projects: list[dict[str, Any]] = await core_service.read_many(Collections.FLEXTERN_PROJECTS, {'_id': {'$in': project_ids}})
    if len(existing_projects) != len(set(project_ids)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Project(s) with id {set(project_ids) - {project["_id"] for project in existing_projects}} not found')
    return existing_projects


# pylint: disable=too-many-locals
async def cohort_project_assignment(request: CohortAndProjectAssignmentRequest, user_id: str):
    existing_client = await validations.check_client_with_app_roles(user_id)
    existing_projects: list[dict[str, Any]] = await _validate_projects(request.project_list)
    existing_users: list[dict[str, Any]] = await _validate_cohort_project_assignment_users(request.user_ids_to_assign)
    project_cohort_ids: list[str] = [project['cohort_id'] for project in existing_projects if project.get('cohort_id')]
    cohort_ids: list[str] = (request.cohort_list or []) + project_cohort_ids

    if not cohort_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='No cohort ids found for the projects')

    await _validate_client_cohort_access(existing_client, cohort_ids)
    cohort_org_unit_list: list[OrganizationUnit] = [OrganizationUnit(unit_type=enums.OrganizationUnitType.COHORT, unit_id=cohort_id) for cohort_id in (request.cohort_list or [])]
    project_org_unit_list: list[OrganizationUnit] = [OrganizationUnit(unit_type=enums.OrganizationUnitType.PROJECT, unit_id=project['_id']) for project in existing_projects]
    org_unit_list: list[OrganizationUnit] = cohort_org_unit_list + project_org_unit_list
    await create_user_org_assignments_bulk(
        {
            (enums.Role.CLIENT.value, existing_user['user_id']): {
                'assigned_to': AssignedEntity(entity_type=enums.Role.CLIENT.value, entity_id=existing_user['user_id']),
                'org_units': org_unit_list,
                'assigned_by': AssignedEntity(entity_type=enums.Role.CLIENT, entity_id=existing_client['user_id']),
                'org_slug_id': existing_client['org_slug_id'],
            }
            for existing_user in existing_users
        }
    )

    user_ids = [user['user_id'] for user in existing_users]
    users_with_emails = await core_service.read_many(Collections.USERS, {'_id': {'$in': user_ids}})
    user_emails = [user['email'] for user in users_with_emails]

    if user_emails:
        email_to_send_notifications = []

        existing_org = await validations.check_organisation(existing_client['org_slug_id'])

        for user_email in user_emails:
            department_names, cohort_names = [], []

            # Get cohort and department information
            if cohort_ids:
                cohorts = await core_service.read_many(Collections.COHORT, {'_id': {'$in': cohort_ids}})
                cohort_names = [cohort['name'] for cohort in cohorts]

                if cohorts and not department_names:
                    cohort_department_ids = [cohort['department_id'] for cohort in cohorts]
                    cohort_departments = await core_service.read_many(Collections.DEPARTMENT, {'_id': {'$in': cohort_department_ids}})
                    department_names.extend([dept['department_identifier'] for dept in cohort_departments])

            name = existing_client['first_name'] + ' ' + existing_client['last_name']
            permissions_html, access_type = await _get_role_permissions_and_access_type(enums.Role.PROJECT_ADVISOR)

            sender_image = None
            if existing_client.get('image_uri'):
                sender_image = await storage.get_presigned_download_url(existing_client['image_uri'], is_private=False, expires_delta=timedelta(days=constants.FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS))

            notification_type = 'ROLE_BASED_INVITATION'

            if existing_projects:
                # Send one email per project
                for project in existing_projects:
                    project_name = project.get('details', {}).get('name', '')
                    cta_url = f"{config.FLEXTERN_URL}/project-details/{project['_id']}"

                    template_keys = ['sender_name', 'sender_image', 'permissions', 'user_type', 'name', 'company_name', 'department_name', 'cta_url', 'cta_text', 'project_name']
                    metadata = {
                        'user_type': access_type,
                        'sender_name': name,
                        'name': name,
                        'company_name': existing_org['company_name'],
                        'department_name': department_names[0] if department_names else '',
                        'cta_url': cta_url,
                        'cta_text': 'Accept',
                        'sender_image': sender_image,
                        'permissions': permissions_html,
                        'project_name': project_name,
                    }

                    email_to_send_notifications.append(
                        {'notification_type': notification_type, 'from_entity_id': user_id, 'to_entity_emails': [user_email], 'template_keys': template_keys, 'metadata': metadata}
                    )
            else:
                # Cohort-based (no projects) - send one email
                cta_url = f'{config.FLEXTERN_URL}'

                template_keys = ['sender_name', 'sender_image', 'permissions', 'user_type', 'name', 'company_name', 'department_name', 'cta_url', 'cta_text']
                metadata = {
                    'user_type': access_type,
                    'sender_name': name,
                    'name': name,
                    'company_name': existing_org['company_name'],
                    'department_name': department_names[0] if department_names else '',
                    'cta_url': cta_url,
                    'cta_text': 'Accept',
                    'sender_image': sender_image,
                    'permissions': permissions_html,
                }

                # Add cohort_name if available
                if request.cohort_list and cohort_names and cohort_names[0]:
                    template_keys.append('cohort_name')
                    metadata['cohort_name'] = cohort_names[0]

                email_to_send_notifications.append(
                    {'notification_type': notification_type, 'from_entity_id': user_id, 'to_entity_emails': [user_email], 'template_keys': template_keys, 'metadata': metadata}
                )

        await servicebus.send_event_to_bus(email_to_send_notifications, config.AZURE_NOTIFICATION_TOPIC)

    return {'message': 'Cohort/project assignment successful'}


async def cohort_project_list(user_id: str, cohort_page: int = 1, cohort_page_size: int = 10, project_page: int = 1, project_page_size: int = 10):
    existing_client = await validations.check_client_with_app_roles(user_id)
    if enums.Role.PROJECT_ADVISOR in existing_client['app_roles']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='You are not authorized to access this resource')
    current_timestamp = date_utils.get_current_timestamp()
    aggregation_query: list[dict[str, Any]] = get_cohort_project_list_aggregation_query(user_id, existing_client['org_slug_id'], current_timestamp, project_page, project_page_size)

    cohorts = await core_service.query_read(Collections.COHORT, aggregation_query, paging_data=True, page=cohort_page, page_size=cohort_page_size)
    return cohorts


async def get_cohort_details(cohort_id: str, user_id: str):
    await validations.validate_client_cohort_access(user_id, cohort_id)
    aggregation_query: list[dict[str, Any]] = get_cohort_details_aggregation_query(date_utils.get_current_timestamp(), cohort_id)
    cohort = await core_service.query_read(Collections.COHORT, aggregation_query)
    cohort_details = cohort[0] if cohort else {}
    return cohort_details
