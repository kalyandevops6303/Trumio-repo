from app.server.models.generic import BaseModel


class ClientInfoCreateDB(BaseModel):
    user_id: str
    first_name: str
    last_name: str
    image_uri: str = ''
