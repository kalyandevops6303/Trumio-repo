import json
import os

base_directory = os.path.dirname(os.path.abspath(__file__))
# Subdirectory containing user-specific JSON schema files
user_schemas_subdirectory = os.path.join(base_directory, 'user_response_schemas')

# Dictionary to hold all loaded JSON schemas from the user_schemas_subdirectory
# Key: filename, Value: parsed JSON content
USER_JSON_RESPONSE_SCHEMAS = {}

# Check if the subdirectory exists to prevent errors if it's missing

for filename in os.listdir(user_schemas_subdirectory):
    if filename.endswith('.json'):
        file_path = os.path.join(user_schemas_subdirectory, filename)
        with open(file_path, encoding='utf-8') as file:
            USER_JSON_RESPONSE_SCHEMAS[filename] = json.load(file)


# Make the specific combined response schema available for import, as it was before.
# This relies on 'toggle_user_org_unit_status_responses.json' being present in USER_JSON_RESPONSE_SCHEMAS.
TOGGLE_USER_ORG_UNIT_STATUS_RESPONSE = USER_JSON_RESPONSE_SCHEMAS.get('toggle_user_org_unit_status_responses.json', {})
