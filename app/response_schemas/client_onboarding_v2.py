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
                            '_id': '670f73ad36a33a22d45ecb76',
                            'org_slug_id': '5bd0fe4f5311236168a109ca',
                            'sub-domain': 'tru',
                            'company_logo': 'https://trumiodevsa.blob.core.windows.net/trumio-public/profile/6710beb143ecdeaeffde0616/19a3779c-4f78-4f18-bb44-14d9a992bb3f.png',
                            'updated_at': 1729346557362,
                            'social_links': [{'platform': 'linkedin', 'url': 'https://linkedin.com'}, {'platform': 'twitter', 'url': ''}, {'platform': 'github', 'url': ''}],
                            'company_industry': {'_id': '648313539a03f542017cde0f', 'name': 'Accounting and Auditing Services'},
                            'company_name': 'Engineering',
                            'company_strength': 100,
                            'company_tagline': 'All is well',
                            'office_address': {
                                'country': {'_id': '6479c2071183add75cda4d4c', 'name': 'Afghanistan'},
                                'state': {'_id': '6479c620a93f95115d358bde', 'name': 'Badakhshan'},
                                'city': {'_id': '6479ed09fe992bcffe28a49b', 'name': 'Ashkāsham'},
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
