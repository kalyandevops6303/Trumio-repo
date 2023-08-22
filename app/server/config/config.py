import os

from dotenv import load_dotenv

load_dotenv()

# APP
PORT = os.environ.get('PORT', 8000)
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'DEBUG')
JWT_SECRET = os.environ.get('JWT_SECRET', os.urandom(32))
LOG_FILE_NAME = os.environ.get('LOG_FILE_NAME', 'app')
LOG_SERIALIZER = os.environ.get('LOG_SERIALIZER', '0') == '1'
# Swagger
DOC_USERNAME = os.environ.get('DOC_USERNAME', 'admin')
DOC_PASSWORD = os.environ.get('DOC_PASSWORD', 'admin')
# Mongo
MONGO_URI = os.environ.get('MONGO_URI', '')
# Google
CLIENT_ID = os.environ.get('CLIENT_ID', '')
CLIENT_SECRET = os.environ.get('CLIENT_SECRET', '')
# Azure
AZURE_STORAGE_CONNECTION_STRING = os.environ.get(
    'AZURE_STORAGE_CONNECTION_STRING',
    'DefaultEndpointsProtocol=https;AccountName=test;AccountKey=test;BlobEndpoint=https://test.blob.core.windows.net/;\
        QueueEndpoint=https://test.queue.core.windows.net/;TableEndpoint=https://test.table.core.windows.net/;FileEndpoint=https://test.file.core.windows.net/;',
)
AZURE_PUBLIC_BLOB_CONTAINER_NAME = os.environ.get('AZURE_PUBLIC_BLOB_CONTAINER_NAME', '')
AZURE_PRIVATE_BLOB_CONTAINER_NAME = os.environ.get('AZURE_PRIVATE_BLOB_CONTAINER_NAME', '')
# Twilio
SENDGRID_API_KEY = os.environ.get('SENDGRID_API_KEY', '')
EMAIL_SENDER = os.environ.get('EMAIL_SENDER', 'test@gmail.com')
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', 'abc123')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', 'abc123')
TWILIO_NUMBER = os.environ.get('TWILIO_NUMBER', '123')

# Firebase
FIREBASE_TYPE = os.environ.get('FIREBASE_TYPE', 'service_account')
FIREBASE_PROJECT_ID = os.environ.get('FIREBASE_PROJECT_ID', '')
FIREBASE_PRIVATE_KEY_ID = os.environ.get('FIREBASE_PRIVATE_KEY_ID', '')
FIREBASE_PRIVATE_KEY = os.environ.get('FIREBASE_PRIVATE_KEY', '').replace('\\n', '\n')
FIREBASE_CLIENT_EMAIL = os.environ.get('FIREBASE_CLIENT_EMAIL', '')
FIREBASE_CLIENT_ID = os.environ.get('FIREBASE_CLIENT_ID', '')
FIREBASE_AUTH_URI = os.environ.get('FIREBASE_AUTH_URI', 'https://accounts.google.com/o/oauth2/auth')
FIREBASE_TOKEN_URI = os.environ.get('FIREBASE_TOKEN_URI', 'https://oauth2.googleapis.com/token')
FIREBASE_AUTH_PROVIDER_X509_CERT_URL = os.environ.get('FIREBASE_AUTH_PROVIDER_X509_CERT_URL', 'https://www.googleapis.com/oauth2/v1/certs')
FIREBASE_CLIENT_X509_CERT_URL = os.environ.get('FIREBASE_CLIENT_X509_CERT_URL', '')
FIREBASE_UNIVERSE_DOMAIN = os.environ.get('FIREBASE_UNIVERSE_DOMAIN', 'googleapis.com')
