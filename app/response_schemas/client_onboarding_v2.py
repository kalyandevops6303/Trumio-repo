# mypy: ignore-errors
# pylint: skip-file
# flake8: noqa

CREATE_CLIENT_ACCOUNT_RESPONSE_SCHEMA = {
    '200': {'description': 'Success', 'content': {'application/json': {'example': {'data': {'message': 'Client account created successfully'}, 'status': 'SUCCESS'}}}}
}

UPDATE_PROFILE_DETAILS_RESPONSE_SCHEMA = {
    '200': {'description': 'Success', 'content': {'application/json': {'example': {'data': {'message': 'Client profile details updated successfully'}, 'status': 'SUCCESS'}}}}
}

GET_CLIENT_ORGANISATION_RESPONSE_SCHEMA = {
    '200': {
        'description': 'Success',
        'content': {
            'application/json': {
                'example': {
                    'data': [
                        {
                            '_id': '670f73ad36b33a12d45ecb75',
                            'org_slug_id': '5bd0fe4f5311d36168a129ca',
                            'sub-domain': 'dummy',
                            'company_logo': 'https://example.com/dummy-image.png',
                            'updated_at': 1729346557362,
                            'social_links': [{'platform': 'linkedin', 'url': 'https://linkedin.com'}, {'platform': 'twitter', 'url': ''}, {'platform': 'github', 'url': ''}],
                            'company_industry': {'_id': '648413539203f542017dde0f', 'name': 'Accounting'},
                            'company_name': 'Abc Company',
                            'company_strength': 100,
                            'company_tagline': 'All is well',
                            'office_address': {
                                'country': {'_id': '6479e2031183ada75cda4d4c', 'name': 'India'},
                                'state': {'_id': '6479c620a93f95115d358bde', 'name': 'Haryana'},
                                'city': {'_id': '6479ed09fe992bcffe28a49b', 'name': 'Rotak'},
                                'street_address': '12, 3',
                                'zip_code': '23232',
                                'building_number': '23232',
                            },
                        }
                    ],
                    'status': 'SUCCESS',
                }
            }
        },
    }
}
