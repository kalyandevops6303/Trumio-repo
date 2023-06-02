BASE_DIR = 'data/'
AUTH_URL = 'https://accounts.google.com/o/oauth2/auth'
TOKEN_URL = 'https://oauth2.googleapis.com/token'

COUNTRIES_DATA_FIELDS = {'name': 1, 'dial_code': 1, 'code': 1, 'latitude': 1, 'longitude': 1}

CITIES_DATA_FIELDS = {'name': 1, 'country_id': 1, 'state_id': 1}

STATE_DATA_FIELDS = {'name': 1, 'country_id': 1}
