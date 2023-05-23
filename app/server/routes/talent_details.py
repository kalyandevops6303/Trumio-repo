from typing import Any

from fastapi import APIRouter, Depends

from app.server.services import talent_details
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get('/talent/details/{user_id}', summary='Get talent details')
async def get_talent_details(user_id: str, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
    data = await talent_details.get_talent_details(user_id)
    return {'data': data, 'status': 'SUCCESS'}
