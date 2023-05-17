from app.server.models.generic import BaseModel


class UserTokensDB(BaseModel):
    user_id: str
    access_token: str
    refresh_token: str
