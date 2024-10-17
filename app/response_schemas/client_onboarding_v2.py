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
                    'data': {
                        '_id': '670f73ad36a33a22d45ecb76',
                        'org_slug_id': '5bd0fe4f5311236168a109ca',
                        'sub-domain': 'tru',
                        'company_name': 'Dummy 2',
                        'company_tagline': 'Dummy tagline',
                        'company_industry': '648313539a03f542017cde64',
                        'company_strength': 100,
                        'company_logo': '',
                        'social_links': [{'platform': 'string', 'url': 'string'}],
                        'updated_at': 1729159606725,
                        'office_address': {
                            'country': '6479c2071183add75cda4db1',
                            'state': '6479c620a93f95115d35923e',
                            'city': '6479ed63fe992bcffe2955ad',
                            'street_address': '12, 3',
                            'zip_code': '23232',
                            'building_number': '23232',
                        },
                    },
                    'status': 'SUCCESS',
                }
            }
        },
    }
}
