from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.features import FeatureModel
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
