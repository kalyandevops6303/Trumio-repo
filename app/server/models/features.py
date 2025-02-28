from app.server.models.generic import BaseModel, Field
from app.server.utils.schema_util import ObjectId


class PermissionToggleModel(BaseModel):
    user_id: ObjectId = Field(..., description='Foreign key referring to the user')
    feature_id: ObjectId = Field(..., description='Foreign key referring to the feature')


class FeatureModel(BaseModel):
    feature_name: str = Field(..., description='Name of the feature')
