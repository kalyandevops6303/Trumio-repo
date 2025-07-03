from typing import Any

from app.server.database import core_data as core_service
from app.server.services import validations
from app.server.services.org_admin.aggregation import get_cohort_clients_aggregation_query, get_cohort_talents_aggregation_query
from app.server.static.collections import Collections
from app.server.utils import date_utils


async def get_cohort_talents(cohort_id: str, user_id: str, page: int = 1, page_size: int = 10) -> dict[str, Any]:
    await validations.validate_client_cohort_access(user_id, cohort_id)
    current_timestamp = date_utils.get_current_timestamp()
    cohort_talents_aggregation: list[dict[str, Any]] = get_cohort_talents_aggregation_query(cohort_id, current_timestamp)

    cohort_talents = await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, cohort_talents_aggregation, page=page, page_size=page_size, paging_data=True)

    return cohort_talents


async def get_cohort_clients(cohort_id: str, user_id: str, page: int = 1, page_size: int = 10) -> dict[str, Any]:
    await validations.validate_client_cohort_access(user_id, cohort_id)
    current_date_timestamp = date_utils.get_current_timestamp()
    cohort_clients_aggregation: list[dict[str, Any]] = get_cohort_clients_aggregation_query(cohort_id, current_date_timestamp)
    cohort_clients = await core_service.query_read(Collections.USER_ORGANIZATION_SCOPE, cohort_clients_aggregation, page=page, page_size=page_size, paging_data=True)

    return cohort_clients
