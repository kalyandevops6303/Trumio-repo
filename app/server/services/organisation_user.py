from typing import Any

import app.server.database.core_data as core_service
from app.server.services import validations
from app.server.static import enums
from app.server.static.collections import Collections


async def toggle_user_status(user_id: str, _token: dict[str, Any]):
    existing_client = await validations.check_client(_token['user_id'])
    existing_user = await validations.check_user(user_id)
    await validations.check_organisation(existing_client['org_slug_id'])

    if existing_user['account_status'] == enums.AccountStatus.ACTIVE.value:
        await core_service.update_one(Collections.USERS, data_filter={'_id': user_id}, update={'$set': {'account_status': enums.AccountStatus.INACTIVE.value}})
    else:
        await core_service.update_one(Collections.USERS, data_filter={'_id': user_id}, update={'$set': {'account_status': enums.AccountStatus.ACTIVE.value}})

    existing_user = await validations.check_user(user_id)

    return {'message': f'User status updated to {existing_user["account_status"].lower()} successfully'}
