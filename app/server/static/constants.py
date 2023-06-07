BASE_DIR = 'data/'
AUTH_URL = 'https://accounts.google.com/o/oauth2/auth'
TOKEN_URL = 'https://oauth2.googleapis.com/token'

COUNTRIES_DATA_FIELDS = {'name': 1, 'dial_code': 1, 'code': 1, 'latitude': 1, 'longitude': 1}

CITIES_DATA_FIELDS = {'name': 1, 'country_id': 1, 'state_id': 1}

STATE_DATA_FIELDS = {'name': 1, 'country_id': 1}

RESET_PASSWORD_TOKEN_FIELDS = {'_id': 0, 'user_id': 1, 'user_type': 1, 'token': 1, 'token_type': 1, 'is_used': 1}

ACCESS_TOKEN_FIELDS = {'_id': 0, 'user_id': 1, 'user_type': 1, 'access_token': 1, 'refresh_token': 1}

AVAILABILITY = {'weekends_avl': 1, 'timezone': 1, 'weekdays_avl': 1}

TALENT_INFO_FIELDS = {
    'languages_speak': 1,
    'languages_read': 1,
    'educational_institute': 1,
    'first_name': 1,
    'tagline': 1,
    'work_experience': 1,
    'rating': 1,
    'hourly_rate': 1,
    'social_links': 1,
    'currency_preference': 1,
    'image_uri': 1,
    'professional_intro': 1,
    'last_name': 1,
    'role': 1,
    'projects_worked_on_count': 1,
    'languages_write': 1,
    'current_residency': 1,
    'expertise': 1,
}

CLIENT_INFO_FIELDS = {
    'company_tagline': 1,
    'educational_institute': 1,
    'company_name': 1,
    'title': 1,
    'company_strength': 1,
    'last_name': 1,
    'currency_preference': 1,
    'office_address': 1,
    'social_links': 1,
    'first_name': 1,
    'company_industry': 1,
    'image_uri': 1,
    'email': 1,
    'project_area_of_interest': 1,
}

PHONE_COUNTRY_FIELDS = {'code': 1, 'dial_code': 1, 'name': 1}

TALENT_FIELDS = {
    'user_type': 1,
    'checkpoint': 1,
    'email_verified': 1,
    'phone': 1,
    'phone_verified': 1,
    'oauth_type': 1,
    'account_status': 1,
    'email': 1,
    'country_code': 1,
    'talent_info': TALENT_INFO_FIELDS,
    'availability': AVAILABILITY,
    'phone_country': PHONE_COUNTRY_FIELDS,
}

CLIENT_FIELDS = {
    'user_type': 1,
    'checkpoint': 1,
    'email_verified': 1,
    'phone': 1,
    'phone_verified': 1,
    'oauth_type': 1,
    'account_status': 1,
    'email': 1,
    'country_code': 1,
    'client_info': CLIENT_INFO_FIELDS,
    'availability': AVAILABILITY,
    'phone_country': PHONE_COUNTRY_FIELDS,
}
