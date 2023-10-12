import re
from typing import Any, Optional

import app.server.database.core_data as core_service
from app.server.services import validations
from app.server.static import constants
from app.server.static.collections import Collections


async def get_client_favourited_teams(search_text: Optional[str], project_id: Optional[str], page: int, page_size: int, token: dict[str, Any]):

    existing_client = await validations.check_client(token['user_id'])  # Client should be validated.
    favourite_teams_query: list[dict[str, Any]] = [
        {
            '$lookup': {
                'from': Collections.FAVOURITES,
                'let': {'team_id': '$_id'},
                'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$fav_by', existing_client['user_id']]}, {'$eq': ['$team_id', '$$team_id']}, {'$eq': ['$is_deleted', False]}]}}}],
                'as': 'favourite',
            }
        },
        {'$match': {'favourite': {'$ne': []}}},
        {'$sort': {'created_at': -1}},
    ]

    if project_id:
        existing_project = await validations.check_project(project_id)
        total_project_profiency_count = len(existing_project['proficiency']['skills']) + len(existing_project['proficiency']['tools'])
        favourite_teams_query.extend(
            [
                {
                    '$addFields': {
                        'skill_matches': {
                            '$size': {'$ifNull': [{'$filter': {'input': {'$ifNull': ['$skills', []]}, 'as': 'skill', 'cond': {'$in': ['$$skill', existing_project['proficiency']['skills']]}}}, []]}
                        },
                        'tool_matches': {
                            '$size': {'$ifNull': [{'$filter': {'input': {'$ifNull': ['$tools', []]}, 'as': 'tool', 'cond': {'$in': ['$$tool', existing_project['proficiency']['tools']]}}}, []]}
                        },
                    }
                },
                {'$addFields': {'total_matches': {'$add': ['$skill_matches', '$tool_matches']}}},
                {'$addFields': {'calculate_percentage': {'$multiply': [{'$divide': ['$total_matches', total_project_profiency_count]}, 100]}}},
                {'$addFields': {'match_percentage': {'$round': ['$calculate_percentage', 0]}}},
                {'$sort': {'match_percentage': -1}},
            ]
        )

    if search_text:
        favourite_teams_query.append(await search_teams(re.escape(search_text.strip())))

    favourite_teams_query.append({'$project': constants.TEAM_FAVOURITE_FIELDS})
    favourite_teams = await core_service.query_read(Collections.TEAM_INFO, aggregate=favourite_teams_query, page=page, page_size=page_size, paging_data=True)

    return favourite_teams


async def search_teams(search_text: str):

    return {'$match': {'$or': [{'name': {'$regex': search_text, '$options': 'i'}}]}}
