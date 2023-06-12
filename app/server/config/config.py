import os

from dotenv import load_dotenv

load_dotenv()


PORT = os.environ.get('PORT', 8000)
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'DEBUG')
JWT_SECRET = os.environ.get('JWT_SECRET', os.urandom(32))
LOG_FILE_NAME = os.environ.get('LOG_FILE_NAME', 'app')
DOC_USERNAME = os.environ.get('DOC_USERNAME', 'admin')
DOC_PASSWORD = os.environ.get('DOC_PASSWORD', 'admin')
MONGO_URI = os.environ.get('MONGO_URI', '')
EMAIL_SENDER = os.environ.get('EMAIL_SENDER', 'test@gmail.com')
CLIENT_ID = os.environ.get('CLIENT_ID', '')
CLIENT_SECRET = os.environ.get('CLIENT_SECRET', '')
AZURE_STORAGE_CONNECTION_STRING = os.environ.get('AZURE_STORAGE_CONNECTION_STRING', '')
AZURE_BLOB_CONTAINER_NAME = os.environ.get('AZURE_BLOB_CONTAINER_NAME', '')
SENDGRID_API_KEY = os.environ.get('SENDGRID_API_KEY', '')
