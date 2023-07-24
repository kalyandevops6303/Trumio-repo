from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models import team_info as team_models
from app.server.services import validators_helper
from app.server.static import localization
from app.server.static.collections import Collections


async def create_team(params: team_models.TeamInfoCreateRequest, _token: dict[str, Any]) -> dict[str, Any]:
    params = params.dict(exclude_none=True)

    # TODO - there is no metadata for services field in mongo yet
    await validators_helper.validate_model_metadata(params)

    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': _token['user_id']})
    if not talent_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    params['created_by'] = _token['user_id']
    params = team_models.TeamInfoCreateDB(**params).dict(exclude_none=True)
    team = await core_service.create_one(Collections.TEAM_INFO, data=params)
    return team


async def update_team(params: team_models.TeamInfoUpdateRequest, _token: dict[str, Any]) -> dict[str, Any]:
    # TODO - who can update team - any team member can.
    params = params.dict(exclude_none=True, by_alias=True)
    team_id = params['_id']
    del params['_id']

    await validators_helper.validate_model_metadata(params)

    team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': team_id})
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)

    team = await core_service.update_one(Collections.TEAM_INFO, data_filter={'_id': team_id}, update={'$set': params})
    return team


async def get_team(team_id: str) -> dict[str, Any]:
    team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': team_id})
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)

    return team


async def get_all_teams_paginated(page: int, page_size: int, search_query: Optional[str]) -> dict[str, Any]:
    if search_query:
        search_filter = {'$match': {'name': {'$regex': search_query, '$options': 'i'}}}

    data = await core_service.query_read(Collections.TEAM_INFO, aggregate=[search_filter], page=page, page_size=page_size, paging_data=True)

    return data


async def delete_team(team_id: str):
    # TODO - who can delete? - functionality not in this milestone
    team = await core_service.read_one(Collections.TEAM_INFO, data_filter={'_id': team_id})
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TEAM_NOT_FOUND)

    await core_service.update_one(Collections.TEAM_INFO, data_filter={'_id': team_id}, update={'$set': {'is_deleted': True}})
