from typing import Any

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

    Returns:
        dict: Inserted feature data.
    """

    created_feature = await features.add_feature(feature_name)
    return {'status': 'SUCCESS', 'data': created_feature}


@router.post('/features/assign', summary='Add a new feature mapping for a user')
async def add_feature_mapping(email: str, feature_name: str, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))):
    """
    Add a new feature mapping for a user.

    Args:
        email (str): email of the user.
        feature_name (str): email of the feature.

    Returns:
        dict: Inserted feature mapping data.
    """
    created_mapping = await features.add_feature_mapping(email, feature_name)
    return {'status': 'SUCCESS', 'data': created_mapping}


@router.get('/features/permitted-features', summary='Returns a list of features the user can access')
async def get_permitted_features(user_id: str, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))):
    """
    Fetch all permitted features for a given user.
    """
    permitted_features = await features.get_permitted_features(user_id)
    return {'status': 'SUCCESS', 'data': permitted_features}


@router.get('/features/all-features', summary='Returns a list of all features')
async def get_all_features(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))):
    """
    Fetch all features.
    """
    all_features = await features.get_all_features()
    return {'status': 'SUCCESS', 'data': all_features}


@router.put('/features/update/{feature_name}', summary='Update a feature by name')
async def update_feature_route(feature_name: str, update_data: dict[str, Any], _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))):
    """
    Updates a feature by its name.

    Args:
        feature_name (str): The name of the feature to update.
        update_data (dict): The update data (e.g., is_deleted).

    Returns:
        dict: A success message or an error.
    """
    result = await features.update_feature_by_name(feature_name, update_data)
    return {'status': 'SUCCESS', 'data': result}
