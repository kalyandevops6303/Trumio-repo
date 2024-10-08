from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.features import FeatureModel, PermissionToggleModel
from app.server.static.collections import Collections


async def add_feature(feature_name: str):
    """
    Add a new feature to the FEATURES collection.

    Args:
        feature_name (str): Name of the feature to be added.

    Returns:
        dict: The inserted feature data.
    """
    # Check if the feature already exists
    existing_feature = await core_service.read_one(Collections.FEATURES, {'feature_name': feature_name})

    if existing_feature:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Feature with this name already exists')

    # Create a new feature document
    new_feature = FeatureModel(feature_name=feature_name)

    # Insert the feature into the FEATURES collection
    created_feature = await core_service.create_one(Collections.FEATURES, new_feature.dict())

    return created_feature


async def add_feature_mapping(email: str, feature_name: str):
    """
    Add a new feature permission mapping for a user.

    Args:
        email (str): email of the user to whom the feature is assigned.
        feature_name (str): ID of the feature being mapped.

    Returns:
        dict: The inserted feature mapping data.
    """
    # Check if the feature exists in the FEATURES collection
    feature = await core_service.read_one(Collections.FEATURES, {'feature_name': feature_name})
    feature_id = feature['_id']

    if not feature:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Feature not found')

    # Check if the user exists in the USERS collection
    user = await core_service.read_one(Collections.USERS, {'email': email})
    user_id = user['_id']

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='User not found')

    existing_mapping = await core_service.read_one(Collections.FEATURE_MAPPING, {'user_id': user_id, 'feature_id': feature_id})

    if existing_mapping:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Feature mapping already exists for this user')

    new_mapping = PermissionToggleModel(user_id=user_id, feature_id=feature_id)

    created_mapping = await core_service.create_one(Collections.FEATURE_MAPPING, new_mapping.dict())

    return created_mapping
