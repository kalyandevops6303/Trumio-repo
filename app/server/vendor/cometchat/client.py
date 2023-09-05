from app.server.config import config
from app.server.vendor.cometchat.chat import CometChat

comet_chat_client = CometChat(app_id=config.COMET_CHAT_APPID, region=config.COMET_CHAT_REGION, api_key=config.COMET_CHAT_API_KEY)
