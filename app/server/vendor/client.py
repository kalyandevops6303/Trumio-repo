# from azure.storage.blob import BlobServiceClient
import firebase_admin
from firebase_admin import credentials
from sendgrid import SendGridAPIClient

from app.server.config import config
from app.server.utils.file_utils import get_firebase_credentials_path


def init_firebase_app():
    # @audit-issue The '_apps' private class is not allowed by pre-commit hooks.
    # if firebase_admin._apps:
    #     return firebase_admin.get_app()
    cred = credentials.Certificate(get_firebase_credentials_path())
    return firebase_admin.initialize_app(cred)


sms_client = {}
email_client = SendGridAPIClient(config.SENDGRID_API_KEY)
# blob_service_client = BlobServiceClient.from_connection_string(config.AZURE_STORAGE_CONNECTION_STRING)
firebase_client = init_firebase_app()
