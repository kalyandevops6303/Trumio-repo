from typing import Any, Optional

from fastapi import APIRouter, Depends

from app.server.services import preferences
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/client/favourites')
async def client_favourites_handler(project_id: Optional[str] = None, page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT]))) -> dict[str, Any]:

    data = await preferences.get_client_favourited_teams(project_id, page, page_size, token)

    return {'status': 'SUCCESS', 'data': data}
