import re
from typing import Any, Literal, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.org_admin.department import (
    AssignedEntity,
    DepartmentCreateAndInvitationRequest,
    DepartmentCreateDB,
    DepartmentCreateRequestDB,
    DepartmentIdentifierRequest,
    DepartmentUpdateRequest,
)
from app.server.models.org_admin.invitations import EmailRole, OrganisationUserInvitationRequest
from app.server.models.org_admin.organization_scope import OrganizationUnit
from app.server.services import validations
from app.server.services.org_admin.aggregation import (
    get_department_cohort_aggregation_query,
    get_department_dept_admin_aggregation_query,
    get_department_history_aggregation_query,
    get_department_project_advisory_aggregation_query,
    get_department_talents_aggregation_query,
)
from app.server.services.org_admin.invitations import invite_organisation_user
from app.server.services.org_admin.organization_scope import create_user_org_assignments_bulk
from app.server.static import aggregate, constants, enums
from app.server.static.collections import Collections
from app.server.utils import date_utils
from app.server.utils.schema_util import ObjectId


class DepartmentService:

    def __init__(self, user_id: ObjectId):
        self.user_id = user_id

    # pylint: disable=too-many-arguments, too-many-positional-arguments
    async def get_all_departments_paginated(
        self,
        page: int = 1,
        page_size: int = 10,
        include_details: bool = True,
        search_query: Optional[str] = None,
        status_filter: enums.OrganizationUnitStatusFilter = enums.OrganizationUnitStatusFilter.ALL,
    ) -> dict[str, Any]:
        existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': self.user_id})
        if not existing_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')

        is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)
        is_department_admin = await validations.check_user_has_role(existing_user, enums.Role.DEPARTMENT_ADMIN)

        if not (is_corporate_admin or is_department_admin):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have required admin privileges')

        base_projection: dict[str, Any] = {'$project': constants.DEPARTMENT_DATA_FIELDS}

        details_pipeline_stages: list[dict[str, Any]] = []

        if include_details:
            details_pipeline_stages = aggregate.DEPARTMENT_DETAILS_PIPELINE
            base_projection['$project'].update(constants.DEPARTMENT_DETAILS_FIELDS)

        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': self.user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client information not found')

        org_slug_id = client_info.get('org_slug_id')
        if not org_slug_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

        pipeline: list[dict[str, Any]] = []
        status_filter_value = (
            [enums.OrganizationUnitStatus.ACTIVE.value, enums.OrganizationUnitStatus.INACTIVE.value] if status_filter == enums.OrganizationUnitStatusFilter.ALL else [status_filter.value]
        )
        if is_corporate_admin:
            pipeline = [{'$match': {'org_slug_id': org_slug_id, 'status': {'$in': status_filter_value}, 'is_deleted': False}}]
        else:
            pipeline = [
                {'$match': {'org_slug_id': org_slug_id, 'status': {'$in': status_filter_value}, 'is_deleted': False}},
                {
                    '$lookup': {
                        'from': Collections.USER_ORGANIZATION_SCOPE,
                        'let': {'department_id': '$_id'},
                        'pipeline': [
                            {
                                '$match': {
                                    '$expr': {
                                        '$and': [
                                            {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.DEPARTMENT.value]},
                                            {'$eq': ['$org_unit.unit_id', '$$department_id']},
                                            {'$eq': ['$assigned_to.entity_id', self.user_id]},
                                            {'$eq': ['$assigned_to.entity_type', enums.Entity.CLIENT.value]},
                                            {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE]},
                                        ]
                                    }
                                }
                            }
                        ],
                        'as': 'department_access',
                    }
                },
                {'$match': {'department_access': {'$ne': []}}},
            ]

        if include_details:
            pipeline.extend(details_pipeline_stages)

        if search_query:
            pipeline.append(
                {
                    '$match': {
                        '$or': [
                            {'department_name': {'$regex': re.escape(search_query.strip()), '$options': 'i'}},
                            {'department_identifier': {'$regex': re.escape(search_query.strip()), '$options': 'i'}},
                        ]
                    }
                }
            )

        pipeline.append({'$sort': {'created_at': -1}})

        pipeline.append(base_projection)

        return await core_service.query_read(Collections.DEPARTMENT, aggregate=pipeline, page=page, page_size=page_size, paging_data=True)

    async def _validate_create_department_request(self, department_list: list[DepartmentCreateRequestDB], existing_client: dict[str, Any]):
        existing_departments = await core_service.read_many(Collections.DEPARTMENT, data_filter={'department_name': {'$in': [department.department_name for department in department_list]}})

        if existing_departments:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Departments already exists')

        return [
            DepartmentCreateDB(
                department_name=department.department_name,
                department_identifier=department.department_identifier,
                org_slug_id=existing_client['org_slug_id'],
                created_by=AssignedEntity(entity_id=existing_client['user_id'], entity_type=enums.Role.CLIENT).model_dump(),
            ).model_dump(exclude_none=True)
            for department in department_list
        ]

    async def create_org_departments(self, department_list: list[DepartmentCreateRequestDB], existing_client: dict[str, Any]):

        create_dept_requests = await self._validate_create_department_request(department_list, existing_client)

        dept_ids = await core_service.create_many(Collections.DEPARTMENT, data=create_dept_requests)

        return dept_ids.get('ids', [])

    async def _validate_users_for_department_assignment(self, existing_user_ids: list[str]):
        users_aggregate_query: list[dict[str, Any]] = [
            {'$match': {'_id': {'$in': existing_user_ids}, 'is_deleted': False}},
            {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'app_roles', 'foreignField': '_id', 'as': 'app_roles_details'}},
            {'$unwind': {'path': '$app_roles_details', 'preserveNullAndEmptyArrays': True}},
            {'$match': {'app_roles_details.name': {'$in': [enums.Role.PROJECT_ADVISOR, enums.Role.DEPARTMENT_ADMIN, enums.Role.FLEXTERN_TALENT]}}},
        ]
        existing_users = await core_service.query_read_all(Collections.USERS, users_aggregate_query)
        existing_user_ids_db = {user['_id'] for user in existing_users}
        error_detail = f'User(s) with id {set(existing_user_ids) - existing_user_ids_db} not found or not eligible for Department assignment.'
        error_detail = error_detail + 'Only Project Advisors, Department Admins and Flextern Talents are eligible.'
        if existing_user_ids_db != set(existing_user_ids):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_detail)
        return existing_users

    async def create_department_and_invitation(self, params: DepartmentCreateAndInvitationRequest):
        try:
            created_department_ids = []
            existing_user = await validations.check_user(self.user_id)
            existing_client = await validations.check_client_with_app_roles(self.user_id)
            department_to_create = [department for department in params.department_list if isinstance(department, DepartmentCreateRequestDB)]
            created_department_ids = await self.create_org_departments(department_to_create, existing_client) if department_to_create else []
            is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)

            if not is_corporate_admin:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

            depts_for_invitation = [department for department in params.department_list if not isinstance(department, DepartmentCreateRequestDB)] + created_department_ids
            if params.user_ids_to_assign:
                existing_users = await self._validate_users_for_department_assignment(params.user_ids_to_assign)
                await create_user_org_assignments_bulk(
                    {
                        (existing_user['user_type'], existing_user['_id']): {
                            'assigned_to': AssignedEntity(entity_type=existing_user['user_type'], entity_id=existing_user['_id']),
                            'org_units': [OrganizationUnit(unit_type=enums.OrganizationUnitType.DEPARTMENT, unit_id=department_id) for department_id in depts_for_invitation],
                            'assigned_by': AssignedEntity(entity_type=enums.Role.CLIENT, entity_id=self.user_id),
                            'org_slug_id': existing_client['org_slug_id'],
                        }
                        for existing_user in existing_users
                    }
                )
            if not params.list_of_email_role:
                return {'message': 'Department created successfully!'}

            organisation_invitation_request = OrganisationUserInvitationRequest(
                list_of_email_role=[
                    EmailRole(email=email_role.email, app_role=email_role.app_role, list_of_department_id=depts_for_invitation, bulk_upload_id=email_role.bulk_upload_id)
                    for email_role in params.list_of_email_role
                ]
            )

            await invite_organisation_user(organisation_invitation_request, self.user_id)

        except HTTPException as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail) from e
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)) from e

        return {'message': 'Department created and users invited successfully'}

    async def toggle_department_status(self, department_id: str):
        existing_user = await validations.check_user(self.user_id)
        existing_client = await validations.check_client_with_app_roles(self.user_id)
        is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)

        if not is_corporate_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

        department = await validations.check_department(department_id)

        if existing_client['org_slug_id'] != department['org_slug_id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='You can only update departments in your organization')

        status_to_update = enums.OrganizationUnitStatus.ACTIVE.value if department['status'] == enums.OrganizationUnitStatus.INACTIVE.value else enums.OrganizationUnitStatus.INACTIVE.value

        await core_service.update_one(Collections.DEPARTMENT, data_filter={'_id': department_id}, update={'$set': {'status': status_to_update}})

        return {'message': f'Department {department["department_name"]} status updated successfully to {status_to_update}'}

    async def update_department(self, department_id: str, params: DepartmentUpdateRequest):
        existing_user = await validations.check_user(self.user_id)
        existing_client = await validations.check_client_with_app_roles(self.user_id)
        is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)

        if not is_corporate_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

        department = await validations.check_department(department_id)

        if existing_client['org_slug_id'] != department['org_slug_id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='You can only update departments in your organization')

        if params.department_name:
            await core_service.update_one(Collections.DEPARTMENT, data_filter={'_id': department_id}, update={'$set': {'department_name': params.department_name}})

        if params.department_identifier:
            await core_service.update_one(Collections.DEPARTMENT, data_filter={'_id': department_id}, update={'$set': {'department_identifier': params.department_identifier}})

        return {'message': 'Department updated successfully'}

    async def get_department_by_id(self, department_id: str):
        existing_client = await validations.check_client_with_app_roles(self.user_id)

        if enums.Role.PROJECT_ADVISOR in existing_client['app_roles']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Project Advisor cannot view department details')

        if enums.Role.DEPARTMENT_ADMIN in existing_client['app_roles']:
            user_department_assignments = await core_service.read_many(
                Collections.USER_ORGANIZATION_SCOPE,
                {
                    'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT,
                    'org_unit.unit_id': department_id,
                    'is_deleted': False,
                    'status': enums.OrganizationUnitStatus.ACTIVE,
                    'assigned_to.entity_id': self.user_id,
                },
            )
            if not user_department_assignments:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Department Admin does not have access to this department')

        department = await core_service.query_read(
            Collections.DEPARTMENT,
            aggregate=[
                {'$match': {'org_slug_id': existing_client['org_slug_id'], '_id': department_id}},
                {'$lookup': {'from': Collections.COHORT, 'localField': '_id', 'foreignField': 'department_id', 'as': 'cohorts'}},
                {'$addFields': {'cohort_count': {'$size': '$cohorts'}}},
                {'$project': {'department_name': 1, 'department_identifier': 1, 'cohort_count': 1, 'status': 1, 'created_at': 1, 'updated_at': 1, 'org_slug_id': 1}},
            ],
        )

        if not department:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Department not found')

        if department[0]['org_slug_id'] != existing_client['org_slug_id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='You can only view departments in your organization')

        return department[0]

    # pylint: disable=too-many-arguments, too-many-positional-arguments
    async def get_department_users(
        self,
        department_id: str,
        entity_type: Literal[enums.Role.TALENT, enums.Role.CLIENT],
        cohort_id_to_exclude: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
        search_text: Optional[str] = None,
    ):
        await validations.validate_client_department_access(self.user_id, department_id)
        cohort_filter: dict[str, Any] = {'department_id': department_id}
        if cohort_id_to_exclude:
            cohort_filter['_id'] = {'$ne': cohort_id_to_exclude}

        department_users_aggregation_query: list[dict[str, Any]] = [
            {'$lookup': {'from': Collections.COHORT, 'pipeline': [{'$match': cohort_filter}], 'as': 'cohort_details'}},
            {'$addFields': {'cohort_ids': {'$map': {'input': '$cohort_details', 'as': 'cohort', 'in': '$$cohort._id'}}}},
            {
                '$match': {
                    '$expr': {
                        '$and': [
                            {'$eq': ['$is_deleted', False]},
                            {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE.value]},
                            {'$eq': ['$assigned_to.entity_type', entity_type]},
                            {
                                '$or': [
                                    {'$and': [{'$eq': ['$org_unit.unit_id', department_id]}, {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.DEPARTMENT.value]}]},
                                    {'$and': [{'$in': ['$org_unit.unit_id', '$cohort_ids']}, {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.COHORT.value]}]},
                                ]
                            },
                        ]
                    }
                }
            },
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$assigned_to.entity_id', 'cohort_ids': '$cohort_ids'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$and': [
                                        {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.COHORT.value]},
                                        {'$eq': ['$assigned_to.entity_id', '$$user_id']},
                                        {'$eq': ['$status', enums.OrganizationUnitStatus.ACTIVE.value]},
                                        {'$eq': ['$org_unit.unit_id', cohort_id_to_exclude]},
                                    ]
                                }
                            }
                        }
                    ],
                    'as': 'user_org_cohort_assignments',
                }
            },
            {'$match': {'user_org_cohort_assignments': {'$size': 0}}},
        ]
        if entity_type == enums.Role.TALENT:
            department_users_aggregation_query.extend(
                [
                    {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'entity_details'}},
                    {'$unwind': {'path': '$entity_details', 'preserveNullAndEmptyArrays': True}},
                    {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
                    {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
                    {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'user_details.app_roles', 'foreignField': '_id', 'as': 'app_roles_details'}},
                    {'$unwind': {'path': '$app_roles_details', 'preserveNullAndEmptyArrays': True}},
                ]
            )
        elif entity_type == enums.Role.CLIENT:
            department_users_aggregation_query.extend(
                [
                    {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'entity_details'}},
                    {'$unwind': {'path': '$entity_details', 'preserveNullAndEmptyArrays': True}},
                    {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
                    {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
                    {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'user_details.app_roles', 'foreignField': '_id', 'as': 'app_roles_details'}},
                    {'$unwind': {'path': '$app_roles_details', 'preserveNullAndEmptyArrays': True}},
                    {'$match': {'app_roles_details.name': {'$in': [enums.Role.PROJECT_ADVISOR]}}},
                ]
            )

        if search_text:
            search_text = re.escape(search_text.strip())
            department_users_aggregation_query.append(
                {
                    '$match': {
                        '$or': [
                            {'entity_details.first_name': {'$regex': search_text, '$options': 'i'}},
                            {'entity_details.last_name': {'$regex': search_text, '$options': 'i'}},
                            {'user_details.email': {'$regex': search_text, '$options': 'i'}},
                        ]
                    }
                }
            )

        department_users_aggregation_query.extend(
            [
                {
                    '$project': {
                        'user_id': '$user_details._id',
                        'first_name': '$entity_details.first_name',
                        'last_name': '$entity_details.last_name',
                        'image_uri': '$entity_details.image_uri',
                        'email': '$user_details.email',
                        'role': '$app_roles_details.name',
                    }
                },
                {
                    '$group': {
                        '_id': '$user_id',
                        'user_id': {'$first': '$user_id'},
                        'first_name': {'$first': '$first_name'},
                        'last_name': {'$first': '$last_name'},
                        'image_uri': {'$first': '$image_uri'},
                        'email': {'$first': '$email'},
                        'role': {'$first': '$role'},
                    }
                },
            ]
        )

        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, department_users_aggregation_query, page, page_size, paging_data=True)

    async def get_department_history(self, user_id: str, department_id: Optional[str] = None, page: int = 1, page_size: int = 10):
        await validations.check_user(self.user_id)
        existing_client = await validations.check_client_with_app_roles(self.user_id)

        if enums.Role.CORPORATE_ADMIN not in existing_client['app_roles']:
            if department_id:
                await validations.validate_client_department_access(self.user_id, department_id)

        department_history_pipeline: list[dict[str, Any]] = get_department_history_aggregation_query(user_id, department_id)

        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE_HISTORY, department_history_pipeline, page, page_size, paging_data=True)

    async def get_department_talents(self, department_id: str, page: int = 1, page_size: int = 10):
        await validations.validate_client_department_access(self.user_id, department_id)
        aggregate_query: list[dict[str, Any]] = get_department_talents_aggregation_query(department_id, date_utils.get_current_timestamp())
        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate_query, page, page_size, paging_data=True)

    async def get_department_cohort(self, department_id: str, page: int = 1, page_size: int = 10):
        await validations.validate_client_department_access(self.user_id, department_id)
        aggregate_query: list[dict[str, Any]] = get_department_cohort_aggregation_query(date_utils.get_current_timestamp(), department_id)
        return await core_service.query_read(Collections.COHORT, aggregate_query, page, page_size, paging_data=True)

    async def get_department_project_advisors(self, department_id: str, page: int = 1, page_size: int = 10):
        await validations.validate_client_department_access(self.user_id, department_id)
        aggregate_query: list[dict[str, Any]] = get_department_project_advisory_aggregation_query(date_utils.get_current_timestamp(), department_id)
        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate_query, page, page_size, paging_data=True)

    async def get_department_dept_admin(self, department_id: str, page: int = 1, page_size: int = 10):
        await validations.validate_client_department_access(self.user_id, department_id)
        aggregate_query: list[dict[str, Any]] = get_department_dept_admin_aggregation_query(date_utils.get_current_timestamp(), department_id, self.user_id)
        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate_query, page, page_size, paging_data=True)

    async def generate_department_identifier(self, params: DepartmentIdentifierRequest):
        existing_user = await validations.check_user(self.user_id)
        existing_client = await validations.check_client_with_app_roles(self.user_id)
        is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)

        if not is_corporate_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Admin privileges')

        department_name = params.department_name
        words_array = department_name.split(' ')
        words_without_filler_words = []
        filler_words_config = await core_service.read_one(Collections.APP_CONFIGS, data_filter={'key': 'FILLER_WORDS', 'is_deleted': False})

        filler_words = filler_words_config.get('words', [])

        for word in words_array:
            cleaned_word = re.sub(r'[^a-zA-Z0-9\s]', '', word)
            if cleaned_word not in filler_words:
                words_without_filler_words.append(cleaned_word)

        department_identifier = ''.join(word[0].upper() for word in words_without_filler_words if word)
        department_identifier_occurences = await core_service.read_many(
            Collections.DEPARTMENT, data_filter={'department_identifier': {'$regex': f'^{department_identifier}(\\d+)?$'}, 'org_slug_id': existing_client['org_slug_id']}
        )

        department_identifier_string = f'{department_identifier}{len(department_identifier_occurences) + 1}'

        return {'department_identifier': department_identifier_string}
