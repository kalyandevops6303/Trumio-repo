from typing import Any

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.services.org_admin.aggregation import get_user_history_aggregation_query
from app.server.static.collections import Collections
from app.server.utils.schema_util import ObjectId


# pylint: disable=too-many-arguments, too-many-positional-arguments, too-many-locals
class OrgAdminTalentService:

    def __init__(self, user_id: ObjectId):
        self.user_id = user_id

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
