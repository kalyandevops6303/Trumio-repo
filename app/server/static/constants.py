from datetime import timedelta

TOTAL_MILLISECONDS_IN_A_DAY = timedelta(days=1).total_seconds() * 1000
LOGGER_SERVICE_NAME = 'user-service'  # This name identifies the logs from this service in a microservice architecture, where logs from different services are centrally collected.

COUNTRIES_DATA_FIELDS = {'name': 1, 'dial_code': 1, 'code': 1, 'latitude': 1, 'longitude': 1, '_id': 1}

CITIES_DATA_FIELDS = {'name': 1, 'country_id': 1, 'state_id': 1, '_id': 1}

STATE_DATA_FIELDS = {'name': 1, 'country_id': 1, '_id': 1}

LOCATION_DATA_FIELDS = {'country': COUNTRIES_DATA_FIELDS, 'state': STATE_DATA_FIELDS, 'city': CITIES_DATA_FIELDS, 'street_address': 1, 'house_number': 1, 'zip_code': 1}

EXPERTISE_DATA_FIELDS = {'name': 1, '_id': 1}
EDUCATION_DATA_FIELDS = {'name': 1, '_id': 1}
CURRENCY_DATA_FIELDS = {'name': 1, '_id': 1, 'code': 1}
INDUSTRY_DATA_FIELDS = {'name': 1, '_id': 1}
ROLE_DATA_FIELDS = {'name': 1, '_id': 1}
PROJECT_AREA_FIELDS = {'name': 1, '_id': 1}
TEAM_SERVICES_FIELDS = {'name': 1, '_id': 1}
TIMEZONE_DATA_FIELDS = {'_id': 1, 'name': 1, 'abbreviation': 1, 'offset': 1, 'offset_name': 1}
LANGUAGES_DATA_FIELDS = {'name': 1, '_id': 1}
RESET_PASSWORD_TOKEN_FIELDS = {'user_id': 1, 'user_type': 1, 'token': 1, 'token_type': 1, 'is_used': 1}

ACCESS_TOKEN_FIELDS = {'_id': 0, 'user_id': 1, 'user_type': 1, 'access_token': 1, 'refresh_token': 1, 'access_token_expires': 1, 'refresh_token_expires': 1}

AVAILABILITY = {'weekends_avl': 1, 'timezone': {'_id': 1, 'name': 1, 'abbreviation': 1, 'offset': 1, 'offset_name': 1}, 'weekdays_avl': 1}

ADDITIONAL_INFO = {
    'gender': 1,
    'educational_institute': {'institute_email': 1, 'institute_email_verify': 1, 'start_year': 1, 'grad_year': 1, 'degree_info': 1, 'institution_info': 1},
    'country_info': 1,
    'identity_verification': 1,
}

TALENT_INFO_FIELDS = {
    'languages_speak': LANGUAGES_DATA_FIELDS,
    'languages_read': LANGUAGES_DATA_FIELDS,
    'educational_institute': {'institution': EDUCATION_DATA_FIELDS, 'education': EDUCATION_DATA_FIELDS},
    'first_name': 1,
    'tagline': 1,
    'work_experience': 1,
    'rating': 1,
    'hourly_rate': 1,
    'social_links': 1,
    'currency_preference': CURRENCY_DATA_FIELDS,
    'image_uri': 1,
    'professional_intro': 1,
    'last_name': 1,
    'role': ROLE_DATA_FIELDS,
    'projects_worked_on_count': 1,
    'languages_write': LANGUAGES_DATA_FIELDS,
    'current_residency': LOCATION_DATA_FIELDS,
    'expertise': {'skills': EXPERTISE_DATA_FIELDS, 'tools': EXPERTISE_DATA_FIELDS, 'certificates': EXPERTISE_DATA_FIELDS},
    'resume': 1,
    'flextern': 1,
    'trumio_talent': 1,
}

TALENT_FLEXTERN_INFO_FIELDS = {
    'languages_speak': LANGUAGES_DATA_FIELDS,
    'languages_read': LANGUAGES_DATA_FIELDS,
    'educational_institute': {'institution': EDUCATION_DATA_FIELDS, 'education': EDUCATION_DATA_FIELDS, 'institute_email': 1, 'institute_email_verify': 1, 'start_year': 1, 'grad_year': 1},
    'other_educational_institutes': {'institution': EDUCATION_DATA_FIELDS, 'education': EDUCATION_DATA_FIELDS},
    'first_name': 1,
    'tagline': 1,
    'work_experience': 1,
    'rating': 1,
    'hourly_rate': 1,
    'social_links': 1,
    'currency_preference': CURRENCY_DATA_FIELDS,
    'image_uri': 1,
    'professional_intro': 1,
    'last_name': 1,
    'role': ROLE_DATA_FIELDS,
    'projects_worked_on_count': 1,
    'languages_write': LANGUAGES_DATA_FIELDS,
    'current_residency': LOCATION_DATA_FIELDS,
    'expertise': {'skills': EXPERTISE_DATA_FIELDS, 'tools': EXPERTISE_DATA_FIELDS, 'certificates': EXPERTISE_DATA_FIELDS},
    'resume': 1,
    'flextern': 1,
    'trumio_talent': 1,
    'org_slug_id': 1,
}

CLIENT_INFO_FIELDS = {
    'company_tagline': 1,
    'company_logo': 1,
    'educational_institute': {'institution': EDUCATION_DATA_FIELDS, 'education': EDUCATION_DATA_FIELDS},
    'company_name': 1,
    'title': 1,
    'company_strength': 1,
    'last_name': 1,
    'currency_preference': CURRENCY_DATA_FIELDS,
    'office_address': LOCATION_DATA_FIELDS,
    'social_links': 1,
    'first_name': 1,
    'company_industry': INDUSTRY_DATA_FIELDS,
    'image_uri': 1,
    'email': 1,
    'project_area_of_interest': {'skills': EXPERTISE_DATA_FIELDS, 'tools': EXPERTISE_DATA_FIELDS, 'area': EXPERTISE_DATA_FIELDS},
    'projects_listed_count': 1,
    'is_org_admin': 1,
    'org_slug_id': 1,
    'department': 1,
    'user_id': 1,
}

PHONE_COUNTRY_FIELDS = {'code': 1, 'dial_code': 1, 'name': 1}

TALENT_FIELDS = {
    'user_type': 1,
    'checkpoint': 1,
    'email_verified': 1,
    'timezone': 1,
    'phone': 1,
    'phone_verified': 1,
    'oauth_type': 1,
    'account_status': 1,
    'email': 1,
    'country_code': 1,
    'talent_info': TALENT_INFO_FIELDS,
    'availability': AVAILABILITY,
    'phone_country': PHONE_COUNTRY_FIELDS,
    'additional_info': ADDITIONAL_INFO,
    'app_roles': 1,
    'is_flextern': 1,
}

TALENT_FLEXTERN_FIELDS = {
    'user_type': 1,
    'checkpoint': 1,
    'email_verified': 1,
    'timezone': 1,
    'phone': 1,
    'phone_verified': 1,
    'oauth_type': 1,
    'account_status': 1,
    'email': 1,
    'country_code': 1,
    'talent_info': TALENT_FLEXTERN_INFO_FIELDS,
    'availability': AVAILABILITY,
    'phone_country': PHONE_COUNTRY_FIELDS,
    'additional_info': ADDITIONAL_INFO,
    'app_roles': 1,
    'is_flextern': 1,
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
    'admin_client_info': CLIENT_INFO_FIELDS,
    'availability': AVAILABILITY,
    'phone_country': PHONE_COUNTRY_FIELDS,
    'app_roles': 1,
    'role_label': 1,
    'is_flextern': 1,
    'timezone': 1,
}

TALENT_SUGGESTION_FIELDS = {
    '_id': 0,
    'user_id': 1,
    'first_name': 1,
    'last_name': 1,
    'rating': 1,
    'projects_worked_on_count': 1,
    'image_uri': 1,
    # NOTE: Added fields.
    'total_matches': 1,
    'match_percentage': 1,
    'total_time_overlap': 1,
    # NOTE: This comes from users collection.
    'user_details.email': 1,
}

TAGS_DATA_FIELDS = {'_id': 1, 'name': 1, 'star': 1}
TEAM_MEMBER_PROJECTION = {'first_name': 1, 'last_name': 1, 'image_uri': 1, 'projects_worked_on_count': 1, 'tagline': 1, 'hourly_rate': 1, 'work_experience': 1, 'rating': 1, 'professional_intro': 1}
TIMEZONE_FIELDS = {'_id': 1, 'offset': 1, 'name': 1, 'offset_name': 1, 'abbreviation': 1}
EXPERTISE_FIELDS = {'skills': {'_id': 1, 'name': 1}, 'tools': {'_id': 1, 'name': 1}, 'certificates': {'_id': 1, 'name': 1}}
LANGUAGES_FIELDS = {'_id': 1, 'name': 1}

TEAM_DETAILS_PROJECTION_WITH_MEMBERS = {
    '_id': 1,
    'name': 1,
    'created_by': TEAM_MEMBER_PROJECTION,
    'timezone': TIMEZONE_FIELDS,
    'skills': EXPERTISE_FIELDS['skills'],
    'tools': EXPERTISE_FIELDS['tools'],
    'introduction': 1,
    'services': 1,
    'team_logo': 1,
    'languages_supported': LANGUAGES_FIELDS,
    'tagline': 1,
    'availability': AVAILABILITY,
    'team_members': TEAM_MEMBER_PROJECTION,
    'is_team_member': 1,
    'user_type': 'TEAM',
    'team_type': 1,
    'club_status': 1,
    'email': 1,
    'creation_status': 1,
    'university_webpage': 1,
    'website': 1,
    'interests': 1,
    'linked_in': 1,
}

TEAM_FAVOURITE_FIELDS = {'_id': 1, 'name': 1, 'team_logo': 1, 'rating': 1, 'match_percentage': 1}

NOTIFICATION_PROJECTION = {'_id': 1, 'notification_type': 1, 'priority': 1, 'title': 1, 'message': 1, 'status': 1, 'path': 1, 'trigger_type': 1, 'created_at': 1}

ISSUE_TYPE_TO_APPROVAL_CONFIG = {
    'missing_skill': ('/static/skills/create', 'SKILLS_MANAGEMENT'),
    'missing_institute': ('/static/institute/create', 'EDUCATIONAL_INSTITUTE_MANAGEMENT'),
    'missing_tool': ('/static/tool/create', 'TOOLS_MANAGEMENT'),
    'missing_assessment': ('', 'ASSESSMENT_MANAGEMENT'),
}

DELEGATE_INVITATION_EXPIRY_IN_DAYS = 6
FLEXTERNSHIP_INVITATION_EXPIRY_IN_DAYS = 7
SECONDARY_STATUS_TRACKER_DICT = {'BIDS': [], 'SIGN': [], 'PAYMENT': [], 'DISPUTE': [], 'MILESTONE': [], 'next': ''}
CLIENT_MANDATORY_DETAILS = ['department', 'title']
ORGANISATION_MANDATORY_DETAILS = ['office_address', 'company_strength', 'company_industry', 'company_tagline']
FLEXTERN_CLIENT_MANDATORY_DETAILS = ['first_name', 'last_name', 'department', 'title']
FLEXTERNSHIP_BLOB_EXPIRY_IN_DAYS = 180

DEPARTMENT_DATA_FIELDS = {
    '_id': 0,
    'department_name': 1,
    'department_identifier': 1,
    'status': 1,
    'department_id': '$_id',
    'org_slug_id': 1,
    'created_at': {'$toDate': '$created_at'},
    'creator_info': 1,
}

DEPARTMENT_DETAILS_FIELDS = {'department_admins': '$department_users', 'user_count': 1, 'talent_count': 1, 'project_count': 1, 'creator_info': 1, 'cohort_count': 1}
