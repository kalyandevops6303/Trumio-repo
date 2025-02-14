from typing import Any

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
    created_feature = await core_service.create_one(Collections.FEATURES, new_feature.model_dump())

    return created_feature


async def add_feature_user_mapping(email: str, feature_name: str):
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

    created_mapping = await core_service.create_one(Collections.FEATURE_MAPPING, new_mapping.model_dump())

    return created_mapping


async def get_permitted_features_for_user(user_id: str, org_slug_id: str):
    """
    Get Permitted features for a particular user.

    Args:
        user_id (str): ID of the user to whom the feature is assigned.
        org_slug_id (str): ID of the organization to which the user belongs.

    Returns:
        list: features and their names.
    """

    permitted_features = []

    # Retrieve the permission toggles for the user
    if org_slug_id:
        data_filter = {'org_slug_id': org_slug_id}
    else:
        data_filter = {'user_id': user_id}

    permission_toggles = await core_service.read_many(Collections.FEATURE_MAPPING, data_filter)

    # Extract feature_ids where permission is 'True'
    feature_ids = [toggle['feature_id'] for toggle in permission_toggles if toggle['is_deleted'] is False]

    if not feature_ids:
        return permitted_features

    # Fetch the matching features from the FEATURES collection based on the feature_ids
    features = await core_service.read_many(Collections.FEATURES, {'_id': {'$in': feature_ids}})

    # Construct the permitted features list
    for feature in features:
        feature_id = feature.get('_id')
        feature_name = feature.get('feature_name')

        if feature_id and feature_name:  # Ensure both are present
            permitted_features.append({'feature_id': feature_id, 'feature_name': feature_name})

    return permitted_features


async def get_all_features():
    """
    Retrieves all the features from the FEATURES collection.

    Returns:
        List of all features with their feature_id and feature_name.
    """
    # Fetch all the features from the FEATURES collection
    features = await core_service.read_many(Collections.FEATURES, {})

    # Construct the feature list
    all_features = []
    for feature in features:
        feature_id = feature.get('_id')
        feature_name = feature.get('feature_name')
        is_deleted = feature.get('is_deleted')

        if feature_id and feature_name is not None:  # Ensure both are present
            all_features.append({'feature_id': feature_id, 'feature_name': feature_name, 'is_deleted': is_deleted})

    return all_features


async def update_feature_by_name(feature_name: str, update_data: dict[str, Any]):
    """
    Updates a feature in the FEATURES collection by its name.

    Args:
        feature_name (str): The name of the feature to update.
        update_data (dict): The data to update, e.g., 'is_deleted' or other fields.

    Returns:
        dict: A success message or an error if the feature was not found.
    """
    if not update_data:
        raise HTTPException(status_code=400, detail='Empty request body')
    # Find the feature by name
    feature = await core_service.read_one(Collections.FEATURES, {'feature_name': feature_name})

    if not feature:
        raise HTTPException(status_code=404, detail='Feature not found')

    # Update the feature with the provided data
    updated_feature = await core_service.update_one(collection_name=Collections.FEATURES, record_id=feature['_id'], update={'$set': update_data})  # Use the feature's ID to perform the update

    if not updated_feature:
        raise HTTPException(status_code=400, detail='Failed to update the feature')

    return {'message': 'Feature updated successfully!'}


async def update_feature_mapping_for_user(mapping_id: str, update_data: dict[str, Any]):
    """
    Updates a feature mapping in the FEATURE_MAPPING collection by its _id.

    Args:
        mapping_id (str): The ID of the feature mapping to update.
        update_data (Dict[str, Any]): The data to update (e.g., is_deleted, user_id, feature_id).

    Returns:
        dict: A success message or an error if the mapping was not found.
    """
    if not update_data:
        raise HTTPException(status_code=400, detail='Empty request body')

    # Find the feature mapping by _id
    mapping = await core_service.read_one(Collections.FEATURE_MAPPING, {'_id': mapping_id})

    if not mapping:
        raise HTTPException(status_code=404, detail='Feature mapping not found')

    # Update the feature mapping with the provided data
    updated_mapping = await core_service.update_one(collection_name=Collections.FEATURE_MAPPING, record_id=mapping_id, update={'$set': update_data})

    if not updated_mapping:
        raise HTTPException(status_code=400, detail='Failed to update the feature mapping')

    return {'message': 'Feature mapping updated successfully!'}
