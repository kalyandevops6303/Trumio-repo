import firebase_admin
from azure.servicebus import ServiceBusClient
from azure.storage.blob import BlobServiceClient
from firebase_admin import credentials
from redis import asyncio as aioredis
from sendgrid import SendGridAPIClient
from twilio.rest import Client

from app.server.config import config


def init_firebase_app():
    firebase_config = {
        'type': config.FIREBASE_TYPE,
        'universe_domain': config.FIREBASE_UNIVERSE_DOMAIN,
        'auth_uri': config.FIREBASE_AUTH_URI,
        'token_uri': config.FIREBASE_TOKEN_URI,
        'auth_provider_x509_cert_url': config.FIREBASE_AUTH_PROVIDER_X509_CERT_URL,
        'project_id': config.FIREBASE_PROJECT_ID,
        'private_key_id': config.FIREBASE_PRIVATE_KEY_ID,
        'private_key': config.FIREBASE_PRIVATE_KEY,
        'client_email': config.FIREBASE_CLIENT_EMAIL,
        'client_id': config.FIREBASE_CLIENT_ID,
        'client_x509_cert_url': config.FIREBASE_CLIENT_X509_CERT_URL,
    }
    cred = credentials.Certificate(firebase_config)
    return firebase_admin.initialize_app(cred)


sms_client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
email_client = SendGridAPIClient(config.SENDGRID_API_KEY)
blob_service_client = BlobServiceClient.from_connection_string(config.AZURE_STORAGE_CONNECTION_STRING)
firebase_client = init_firebase_app()
servicebus_client = ServiceBusClient.from_connection_string(config.AZURE_SERVICE_BUS_CONNECTION)
redis_client = aioredis.Redis(host=config.REDIS_HOST, port=config.REDIS_PORT, password=config.REDIS_PASSWORD, ssl=True)
