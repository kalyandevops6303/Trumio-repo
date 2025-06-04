from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.server.services import preferences
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/client/favourites', deprecated=True)
async def client_favourites_handler(
    search_text: Optional[str] = Query(default=None), project_id: Optional[str] = None, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))
) -> dict[str, Any]:

    data = await preferences.get_client_favourited_teams(search_text, project_id, page, page_size, token)

    return {'status': 'SUCCESS', 'data': data}
