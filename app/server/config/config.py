import os

from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

from app.server.logger.custom_logger import logger

# Azure
AZURE_KEYVAULT_NAME = os.environ.get('AzureKeyVaultName', '')
AZURE_KEY_VAULT_URL = f'https://{AZURE_KEYVAULT_NAME}.vault.azure.net'

# Setup Azure Key Vault Client only if AZURE_KEYVAULT_NAME is provided
credential = DefaultAzureCredential() if AZURE_KEYVAULT_NAME else None
client = SecretClient(vault_url=AZURE_KEY_VAULT_URL, credential=credential) if AZURE_KEYVAULT_NAME else None


def get_secret(secret_name, default_value=None):
    if client:
        try:
            return client.get_secret(secret_name).value
        except Exception:  # pylint: disable=broad-except
            # handle specific exceptions as necessary
            logger.error(f'Error getting secret: {secret_name}')
    return os.environ.get(secret_name, default_value)


# Defaults
PROXY_API_PREFIX = '/user'
APP_TITLE = 'User Management Service-test'
APP_VERSION = '1.0.0'

# APP
JWT_SECRET = get_secret('JwtSecret', os.urandom(32))

# Swagger
DOC_USERNAME = get_secret('DocUsername', 'admin')
DOC_PASSWORD = get_secret('DocPassword', 'admin')

# Mongo
MONGO_URI = get_secret('MongoUri', '')

# Google
GOOGLE_CLIENT_ID = get_secret('GoogleClientId', '')

# Azure
AZURE_STORAGE_CONNECTION_STRING = get_secret(
    'AzureStorageConnectionString',
    'DefaultEndpointsProtocol=https;AccountName=test;AccountKey=test;BlobEndpoint=https://test.blob.core.windows.net/;'
    'QueueEndpoint=https://test.queue.core.windows.net/;TableEndpoint=https://test.table.core.windows.net/;FileEndpoint=https://test.file.core.windows.net/;',
)
AZURE_PUBLIC_BLOB_CONTAINER_NAME = get_secret('AzurePublicBlobContainerName', '')
AZURE_PRIVATE_BLOB_CONTAINER_NAME = get_secret('AzurePrivateBlobContainerName', '')
AZURE_SERVICE_BUS_CONNECTION = get_secret('AzureServiceBusConnectionString', '')
AZURE_SERVICE_TOPIC = get_secret('AzureServiceTopicName', '')
AZURE_NOTIFICATION_TOPIC = get_secret('AzureNotificationTopicName', '')

# Twilio
SENDGRID_API_KEY = get_secret('SendgridApiKey', '')
EMAIL_SENDER = get_secret('EmailSender', 'test@gmail.com')
TWILIO_ACCOUNT_SID = get_secret('TwilioAccountSid', 'abc123')
TWILIO_AUTH_TOKEN = get_secret('TwilioAuthToken', 'abc123')
TWILIO_MESSAGING_SERVICE_SID = get_secret('TwilioMessagingServiceSid', '')

# Firebase
FIREBASE_TYPE = get_secret('FirebaseType', 'service_account')
FIREBASE_PROJECT_ID = get_secret('FirebaseProjectId', '')
FIREBASE_PRIVATE_KEY_ID = get_secret('FirebasePrivateKeyId', '')
FIREBASE_PRIVATE_KEY = get_secret('FirebasePrivateKey', '').replace('\\n', '\n')
FIREBASE_CLIENT_EMAIL = get_secret('FirebaseClientEmail', '')
FIREBASE_CLIENT_ID = get_secret('FirebaseClientId', '')
FIREBASE_AUTH_URI = get_secret('FirebaseAuthUri', 'https://accounts.google.com/o/oauth2/auth')
FIREBASE_TOKEN_URI = get_secret('FirebaseTokenUri', 'https://oauth2.googleapis.com/token')
FIREBASE_AUTH_PROVIDER_X509_CERT_URL = get_secret('FirebaseAuthProviderX509CertUrl', 'https://www.googleapis.com/oauth2/v1/certs')
FIREBASE_CLIENT_X509_CERT_URL = get_secret('FirebaseClientX509CertUrl', '')
FIREBASE_UNIVERSE_DOMAIN = get_secret('FirebaseUniverseDomain', 'googleapis.com')

# Cometchat
COMET_CHAT_APPID = get_secret('CometAppId', '')
COMET_CHAT_REGION = get_secret('CometChatRegion', '')
COMET_CHAT_API_KEY = get_secret('CometChatApiKey', '')

# Stripe
STRIPE_API_KEY = get_secret('StripeApiKey', '')
STRIPE_MAIN_ENDPOINT_SECRET = get_secret('StripeMainEndpointSecret', '')
STRIPE_CONNECT_ENDPOINT_SECRET = get_secret('StripeConnectEndpointSecret', '')

# Validity in minutes
ACCESS_TOKEN_VALIDITY = int(get_secret('AccessTokenValidity', 1440))
REFRESH_TOKEN_VALIDITY = int(get_secret('RefreshTokenValidity', 2880))
RESET_PASSWORD_TOKEN_VALIDITY = int(get_secret('ResetPasswordTokenValidity', 5))
GENERATE_DEEP_LINK_VALIDITY = int(get_secret('GenerateDeepLinkValidity', 60))
REFERRAL_INVITATION_VALIDITY = int(get_secret('ReferralInvitationValidity', 60))

# Login Retry Count
LOGIN_RETRY_COUNT = int(get_secret('LoginRetryCount', 5))

# Blob
REDIRECTION_BLOB_BASE_URI = get_secret('RedirectionBlobBaseUri', '')

# Rate Limiting
MAX_REQUEST_ALLOWED = int(get_secret('MaxRequestAllowed', 5))
MAX_REQUEST_ALLOWED_RESUME_PER_DAY = int(get_secret('MaxRequestAllowedResumePerDay', 100))
# the maximum allowed request within the # given time window in seconds
WINDOW_SIZE_OF_MAX_REQUEST = int(get_secret('WindowSizeOfMaxRequest', 60))

# Redis
REDIS_HOST = get_secret('RedisHost', '')
REDIS_PORT = int(get_secret('RedisPort', 12480))
REDIS_PASSWORD = get_secret('RedisPassword', '')
REDIS_DB = int(get_secret('RedisDb', 0))


COOKIE_DOMAIN = get_secret('CookieDomain', 'tru-dev.trumio.ai')
PROJECT_SERVICE_URL = get_secret('ProjectServiceUrl', 'https://tru-uat-api.trumio.ai/projectv2/api/v1')

# Freshdesk
FRESHDESK_TALENT_API_KEY = get_secret('FreshdeskTalentApiKey', '')
FRESHDESK_CLIENT_API_KEY = get_secret('FreshdeskClientApiKey', '')
FRESHDESK_TALENT_API_URL = get_secret('FreshdeskTalentApiUrl', '')
FRESHDESK_CLIENT_API_URL = get_secret('FreshdeskClientApiUrl', '')
PORT = get_secret('Port', 8000)

ALLOWED_ORIGINS = get_secret('AllowedOrigins', '')

# Application urls
FLEXTERN_URL = get_secret('FlexternUrl', '')
ORG_ADMIN_URL = get_secret('OrgAdminUrl', '')
