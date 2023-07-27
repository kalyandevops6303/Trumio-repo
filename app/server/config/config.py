import os

from dotenv import load_dotenv

load_dotenv()

# APP
PORT = os.environ.get('PORT', 8000)
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'DEBUG')
JWT_SECRET = os.environ.get('JWT_SECRET', os.urandom(32))
LOG_FILE_NAME = os.environ.get('LOG_FILE_NAME', 'app')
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
SECRET_KEY = 'Uy7tyduFfFrjlksFgEfRlhyZViHlvt82'
