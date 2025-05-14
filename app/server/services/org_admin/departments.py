from typing import Any, Literal

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.department import DepartmentCreateDB, DepartmentCreateRequest
from app.server.services import validations
from app.server.static import aggregate, constants, enums, localization
from app.server.static.collections import Collections
from app.server.utils.schema_util import ObjectId


class DepartmentService:

    def __init__(self, user_id: ObjectId):
        self.user_id = user_id

    async def create_department(self, params: DepartmentCreateRequest):
        existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': self.user_id})
        if not existing_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')

        is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)
        if not is_corporate_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': self.user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client information not found')

        org_slug_id = client_info['org_slug_id']
        if not org_slug_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

        department = params.model_dump(exclude_none=True)
        department['org_slug_id'] = org_slug_id

        department_exists = await core_service.read_one(Collections.DEPARTMENT, data_filter={'department_name': params.department_name, 'org_slug_id': org_slug_id}, options={'_id': 1})

        if department_exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=localization.EXCEPTION_DEPARTMENT_ALREADY_EXISTS)

        department['created_by'] = {'entity_type': enums.Entity.CORPORATE_ADMIN, 'entity_id': self.user_id}

        department_to_create = DepartmentCreateDB(**department)
        created_department = await core_service.create_one(Collections.DEPARTMENT, department_to_create.model_dump())

        return created_department

    async def get_all_departments_paginated(self, page: int = 1, page_size: int = 10, include_details: bool = True) -> dict[str, Any]:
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

        if is_corporate_admin:
            pipeline = [{'$match': {'org_slug_id': org_slug_id}}]
        else:
            pipeline = [
                {'$match': {'org_slug_id': org_slug_id}},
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

        pipeline.append(base_projection)

        return await core_service.query_read(Collections.DEPARTMENT, aggregate=pipeline, page=page, page_size=page_size, paging_data=True)

    async def toggle_department_status(self, department_id: str):
        existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': self.user_id})
        is_corporate_admin = await validations.check_user_has_role(existing_user, enums.Role.CORPORATE_ADMIN)

        if not is_corporate_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have Corporate Admin privileges')

        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': self.user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client information not found')

        org_slug_id = client_info.get('org_slug_id')
        if not org_slug_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

        department = await core_service.read_one(Collections.DEPARTMENT, data_filter={'_id': department_id})
        if not department:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Department not found')

        if org_slug_id != department['org_slug_id']:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='You can only update departments in your organization')

        if department['status'] == enums.OrganizationUnitStatus.ACTIVE.value:
            await core_service.update_one(Collections.DEPARTMENT, data_filter={'_id': department_id}, update={'$set': {'status': enums.OrganizationUnitStatus.INACTIVE.value}})
        else:
            await core_service.update_one(Collections.DEPARTMENT, data_filter={'_id': department_id}, update={'$set': {'status': enums.OrganizationUnitStatus.ACTIVE.value}})

        updated_department_status = {enums.OrganizationUnitStatus.ACTIVE.value if department['status'] == enums.OrganizationUnitStatus.INACTIVE.value else enums.OrganizationUnitStatus.INACTIVE.value}
        return {'message': f'Department {department["department_name"]} status updated successfully to {updated_department_status}'}

    async def get_department_users(self, department_id: str, entity_type: Literal[enums.Role.TALENT, enums.Role.CLIENT], page: int = 1, page_size: int = 10):
        await validations.validate_client_department_access(self.user_id, department_id)
        department_users_aggregation_query: list[dict[str, Any]] = [
            {'$lookup': {'from': Collections.COHORT, 'pipeline': [{'$match': {'department_id': department_id}}], 'as': 'cohort_details'}},
            {
                '$match': {
                    'org_unit.unit_id': department_id,
                    'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT,
                    'is_deleted': False,
                    'status': enums.OrganizationUnitStatus.ACTIVE,
                    'assigned_to.entity_type': entity_type,
                }
            },
        ]
        if entity_type == enums.Role.TALENT:
            department_users_aggregation_query.extend(
                [
                    {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'entity_details'}},
                    {'$unwind': {'path': '$entity_details', 'preserveNullAndEmptyArrays': True}},
                ]
            )
        elif entity_type == enums.Role.CLIENT:
            department_users_aggregation_query.extend(
                [
                    {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'assigned_to.entity_id', 'foreignField': 'user_id', 'as': 'entity_details'}},
                    {'$unwind': {'path': '$entity_details', 'preserveNullAndEmptyArrays': True}},
                ]
            )

        department_users_aggregation_query.extend(
            [
                {'$lookup': {'from': Collections.USERS, 'localField': 'assigned_to.entity_id', 'foreignField': '_id', 'as': 'user_details'}},
                {'$unwind': {'path': '$user_details', 'preserveNullAndEmptyArrays': True}},
                {
                    '$project': {
                        'user_id': '$entity_details.user_id',
                        'first_name': '$entity_details.first_name',
                        'last_name': '$entity_details.last_name',
                        'image_uri': '$entity_details.image_uri',
                        'email': '$user_details.email',
                    }
                },
            ]
        )
        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, department_users_aggregation_query, page, page_size, paging_data=True)
