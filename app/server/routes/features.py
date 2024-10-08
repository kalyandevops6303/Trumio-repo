from fastapi import APIRouter, Depends

from app.server.services import features
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/features/add', summary='Add a new feature')
async def add_feature(feature_name: str, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))):
    """
    Add a new feature to the system.

    Args:
        feature_name (str): Name of the feature.
        is_enabled (bool): Boolean indicating if the feature is enabled.

    Returns:
        dict: Inserted feature data.
    """

    created_feature = await features.add_feature(feature_name)
    return {'status': 'SUCCESS', 'data': created_feature}
