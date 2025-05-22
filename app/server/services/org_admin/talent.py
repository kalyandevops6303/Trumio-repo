from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services import validations
from app.server.services.org_admin.aggregation import get_talent_list_aggregation_query
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils
from app.server.utils.schema_util import ObjectId


class OrgAdminTalentService:

    def __init__(self, user_id: ObjectId):
        self.user_id = user_id

    async def get_all_talents_paginated(self) -> dict[str, Any]:
        """
        Get all the talents in the organization with their department and cohort information
        """
        existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': self.user_id})
        if not existing_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')

        existing_client = await validations.check_client_with_app_roles(self.user_id)
        is_org_admin = enums.OrganisationUserRole.CORPORATE_ADMIN.value in existing_client.get('app_roles', [])
        if not is_org_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_FORBIDDEN_ACCESS)

        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': self.user_id})
        if not client_info:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Client info not found')

        org_slug_id = client_info['org_slug_id']
        current_timestamp = date_utils.get_current_timestamp()

        pipeline: list[dict[str, Any]] = get_talent_list_aggregation_query(org_slug_id, current_timestamp)

        return await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, aggregate=pipeline)
