BASE_DIR = 'data/'
AUTH_URL = 'https://accounts.google.com/o/oauth2/auth'
TOKEN_URL = 'https://oauth2.googleapis.com/token'

COUNTRIES_DATA_FIELDS = {'name': 1, 'dial_code': 1, 'code': 1, 'latitude': 1, 'longitude': 1}

CITIES_DATA_FIELDS = {'name': 1, 'country_id': 1, 'state_id': 1}

STATE_DATA_FIELDS = {'name': 1, 'country_id': 1}

RESET_PASSWORD_TOKEN_FIELDS = {'_id': 0, 'user_id': 1, 'user_type': 1, 'token': 1, 'token_type': 1, 'is_used': 1}

ACCESS_TOKEN_FIELDS = {'_id': 0, 'user_id': 1, 'user_type': 1, 'access_token': 1, 'refresh_token': 1}

TALENT_FIELDS = {
    'created_at': 0,
    'updated_at': 0,
    'is_deleted': 0,
    'last_active': 0,
    'last_login': 0,
    'talent_info.created_at': 0,
    'talent_info.updated_at': 0,
    'talent_info.is_deleted': 0,
    'availability.created_at': 0,
    'availability.updated_at': 0,
    'availability.is_deleted': 0,
    'phone_country.is_deleted': 0,
    'phone_country.created_at': 0,
    'phone_country.updated_at': 0,
}
CLIENT_FIELDS = {
    'created_at': 0,
    'updated_at': 0,
    'is_deleted': 0,
    'last_active': 0,
    'last_login': 0,
    'client_info.created_at': 0,
    'client_info.updated_at': 0,
    'client_info.is_deleted': 0,
    'availability.created_at': 0,
    'availability.updated_at': 0,
    'availability.is_deleted': 0,
    'phone_country.is_deleted': 0,
    'phone_country.created_at': 0,
    'phone_country.updated_at': 0,
}
