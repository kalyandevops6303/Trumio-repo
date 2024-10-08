from app.server.models.generic import BaseModel, Field


class PermissionToggleModel(BaseModel):
    user_id: str = Field(..., description='Foreign key referring to the user')
    feature_id: str = Field(..., description='Foreign key referring to the feature')


class FeatureModel(BaseModel):
    feature_name: str = Field(..., description='Name of the feature')
