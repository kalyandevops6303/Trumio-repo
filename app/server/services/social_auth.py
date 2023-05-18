from google.auth.transport import requests
from google.oauth2 import id_token

from app.server.static.constants import CLIENT_ID


def verify_token(token: str):
    return id_token.verify_oauth2_token(token, requests.Request(), CLIENT_ID)
