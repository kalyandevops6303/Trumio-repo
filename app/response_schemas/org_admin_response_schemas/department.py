import json
import os

base_directory = os.path.dirname(os.path.abspath(__file__))
# Subdirectory containing department-specific JSON schema files
department_schemas_subdirectory = os.path.join(base_directory, 'department_response_schemas')

# Dictionary to hold all loaded JSON schemas from the department_schemas_subdirectory
# Key: filename, Value: parsed JSON content
DEPARTMENT_JSON_RESPONSE_SCHEMAS = {}

# Check if the subdirectory exists to prevent errors if it's missing
if os.path.exists(department_schemas_subdirectory):
    for filename in os.listdir(department_schemas_subdirectory):
        if filename.endswith('.json'):
            file_path = os.path.join(department_schemas_subdirectory, filename)
            with open(file_path, encoding='utf-8') as file:
                DEPARTMENT_JSON_RESPONSE_SCHEMAS[filename] = json.load(file)

# Make the specific response schemas available for import
GET_DEPARTMENT_TALENTS_RESPONSES = DEPARTMENT_JSON_RESPONSE_SCHEMAS.get('get_department_talents_responses.json', {})
GET_DEPARTMENT_COHORT_RESPONSES = DEPARTMENT_JSON_RESPONSE_SCHEMAS.get('get_department_cohort_responses.json', {})
GET_DEPARTMENT_PROJECT_ADVISORS_RESPONSES = DEPARTMENT_JSON_RESPONSE_SCHEMAS.get('get_department_project_advisors_responses.json', {})
GET_DEPARTMENT_DEPARTMENT_ADMINS_RESPONSES = DEPARTMENT_JSON_RESPONSE_SCHEMAS.get('get_department_department_admins_responses.json', {})
GET_DEPARTMENT_HISTORY_RESPONSES = DEPARTMENT_JSON_RESPONSE_SCHEMAS.get('department_history_response_schema.json', {})
GET_DEPARTMENT_GENERATE_IDENTIFIER_RESPONSES = DEPARTMENT_JSON_RESPONSE_SCHEMAS.get('get_department_generate_identifier_schema.json', {})
