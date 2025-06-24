import re
from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services import validations
from app.server.services.org_admin.aggregation import get_talent_list_aggregation_query, get_user_history_aggregation_query
from app.server.static import enums
from app.server.static.collections import Collections
from app.server.utils import date_utils
from app.server.utils.schema_util import ObjectId


# pylint: disable=too-many-arguments, too-many-positional-arguments, too-many-locals
class OrgAdminTalentService:

    def __init__(self, user_id: ObjectId):
        self.user_id = user_id

    async def get_all_talents_paginated(
        self,
        search_query: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
        department_filter: Optional[list[str]] = None,
        cohort_filter: Optional[list[str]] = None,
        status_filter: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """
        Get all the talents in the organization with their department and cohort information
        """
        existing_client = await validations.check_client_with_app_roles(self.user_id)
        if not existing_client:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client not found')

        app_roles = existing_client.get('app_roles', [])
        is_corporate_admin = enums.OrganisationUserRole.CORPORATE_ADMIN.value in app_roles
        is_department_admin = enums.OrganisationUserRole.DEPARTMENT_ADMIN.value in app_roles

        if not (is_corporate_admin or is_department_admin):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='User does not have required admin privileges')

        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': self.user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client info not found')

        org_slug_id = client_info.get('org_slug_id')
        if not org_slug_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Organization slug ID not found')

        current_timestamp = date_utils.get_current_timestamp()

        talent_pipeline: list[dict[str, Any]]

        if is_corporate_admin:
            talent_pipeline = get_talent_list_aggregation_query(
                org_slug_id=org_slug_id,
                current_timestamp=current_timestamp,
                department_ids=None,
                department_filter=department_filter,
                cohort_filter=cohort_filter,
                status_filter=status_filter,
                page=page,
                page_size=page_size,
            )
        else:
            pipeline = [
                {
                    '$match': {
                        'org_slug_id': org_slug_id,
                        'org_unit.unit_type': enums.OrganizationUnitType.DEPARTMENT.value,
                        'assigned_to.entity_id': self.user_id,
                        'assigned_to.entity_type': enums.Entity.CLIENT.value,
                        'is_deleted': False,
                    }
                },
                {'$lookup': {'from': Collections.DEPARTMENT, 'localField': 'org_unit.unit_id', 'foreignField': '_id', 'as': 'departments_id'}},
                {'$unwind': {'path': '$departments_id', 'preserveNullAndEmptyArrays': True}},
                {'$match': {'departments_id.status': enums.OrganizationUnitStatus.ACTIVE.value}},
                {'$group': {'_id': None, 'department_ids': {'$addToSet': '$departments_id._id'}}},
                {'$project': {'_id': 0, 'department_ids': 1}},
            ]
            # If department admin is not assigned to any department, return empty result
            department_scope = await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate=pipeline)
            department_ids = department_scope[0].get('department_ids', []) if department_scope else []

            if not department_ids:
                return {
                    'data': {'talents': [], 'department_counts': [], 'cohort_counts': [], 'status_counts': []},
                    'metadata': {'current_page': page, 'page_size': page_size, 'total_records': 0, 'has_next_page': False},
                }

            talent_pipeline = get_talent_list_aggregation_query(
                org_slug_id=org_slug_id,
                current_timestamp=current_timestamp,
                department_ids=department_ids,
                department_filter=department_filter,
                cohort_filter=cohort_filter,
                status_filter=status_filter,
                page=page,
                page_size=page_size,
            )

        if search_query:
            search_stage = {
                '$match': {
                    '$or': [
                        {'talent_details.first_name': {'$regex': re.escape(search_query.strip()), '$options': 'i'}},
                        {'talent_details.last_name': {'$regex': re.escape(search_query.strip()), '$options': 'i'}},
                        {'user_details.email': {'$regex': re.escape(search_query.strip()), '$options': 'i'}},
                    ]
                }
            }
            talent_pipeline.insert(-1, search_stage)

        result = await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate=talent_pipeline)

        # If no results are found, return proper metadata
        if not result or not result[0]['talents']:
            return {
                'data': {'talents': [], 'department_counts': [], 'cohort_counts': [], 'status_counts': []},
                'metadata': {'current_page': page, 'page_size': page_size, 'total_records': 0, 'has_next_page': False},
            }

        total_records = result[0]['total_count'][0]['count'] if result[0]['total_count'] else 0

        # using facet in the root level so taking the first element
        return {
            'data': {'talents': result[0]['talents'], 'department_counts': result[0]['department_counts'], 'cohort_counts': result[0]['cohort_counts'], 'status_counts': result[0]['status_counts']},
            'metadata': {'current_page': page, 'page_size': page_size, 'total_records': total_records, 'has_next_page': (page * page_size) < total_records},
        }

    @staticmethod
    async def get_user_history(user_id: str) -> dict[str, Any]:
        """
        Get the history of the talents in the organization
        """
        existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id, 'is_deleted': False})
        if not existing_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')

        user_history_pipeline: list[dict[str, Any]] = get_user_history_aggregation_query(user_id=user_id)
        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE_HISTORY, aggregate=user_history_pipeline)
