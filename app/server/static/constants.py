BASE_DIR = 'data/'
AUTH_URL = 'https://accounts.google.com/o/oauth2/auth'
TOKEN_URL = 'https://oauth2.googleapis.com/token'

COUNTRIES_DATA_FIELDS = {'name': 1, 'dial_code': 1, 'code': 1, 'latitude': 1, 'longitude': 1}

CITIES_DATA_FIELDS = {'name': 1, 'country_id': 1, 'state_id': 1}

STATE_DATA_FIELDS = {'name': 1, 'country_id': 1}

RESET_PASSWORD_TOKEN_FIELDS = {'_id': 0, 'user_id': 1, 'user_type': 1, 'token': 1, 'token_type': 1, 'is_used': 1}

ACCESS_TOKEN_FIELDS = {'_id': 0, 'user_id': 1, 'user_type': 1, 'access_token': 1, 'refresh_token': 1}
