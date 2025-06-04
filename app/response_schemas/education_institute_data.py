import json
import os

base_directory = os.path.dirname(os.path.abspath(__file__))
subdirectory = os.path.join(base_directory, 'education_institute_data_response_schemas')

json_response_schemas = {}

for filename in os.listdir(subdirectory):
    if filename.endswith('.json'):
        file_path = os.path.join(subdirectory, filename)
        with open(file_path, encoding='utf-8') as file:
            json_response_schemas[filename] = json.load(file)
