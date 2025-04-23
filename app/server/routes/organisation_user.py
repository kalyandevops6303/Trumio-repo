from fastapi import APIRouter, Depends

from app.server import enums
from app.server.services import organisation_user
from app.server.utils import JWTAuthUser

router = APIRouter()


@router.put('/organisation/user/{user_id}/status/toggle')
async def toggle_user_status(user_id: str, _token=Depends(JWTAuthUser([enums.Role.CLIENT]))):
    data = await organisation_user.toggle_user_status(user_id, _token)
    return {'status': 'SUCCESS', 'data': data}
