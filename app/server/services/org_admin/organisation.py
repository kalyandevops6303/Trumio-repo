from typing import Any, Optional

from bson import ObjectId
from fastapi import HTTPException

import app.server.database.core_data as core_service
from app.server.models.org_admin.organisation import OrganisationDetailsRequest, OrganisationUpdateDB
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.vendor import storage


async def validate_city_state_and_country_in_db(billing_address: Optional[dict[str, Any]] = None):

    if not billing_address:
        return

    if billing_address.city and not await core_service.read_one(Collections.CITIES, data_filter={'_id': billing_address.city}):
        raise HTTPException(status_code=404, detail=localization.EXCEPTION_CITY_NOT_FOUND)

    if billing_address.state and not await core_service.read_one(Collections.STATES, data_filter={'_id': billing_address.state}):
        raise HTTPException(status_code=404, detail=localization.EXCEPTION_STATE_NOT_FOUND)

    if billing_address.country and not await core_service.read_one(Collections.COUNTRIES, data_filter={'_id': billing_address.country}):
        raise HTTPException(status_code=404, detail=localization.EXCEPTION_COUNTRY_NOT_FOUND)


async def update_organisation_details(params: OrganisationDetailsRequest, token: dict[str, Any], is_new_org: bool = False):
    user_id = token['user_id']
    input_data = params.model_dump(exclude_unset=True)
    # Check if user has corporate admin privileges
    if not is_new_org:
        client_info = await core_service.read_one(Collections.CLIENT_INFO, data_filter={'user_id': user_id})
        if not client_info:
            raise HTTPException(status_code=404, detail=localization.EXCEPTION_CLIENT_NOT_FOUND)

        org_details = await core_service.read_one(Collections.ORGANIZATION, data_filter={'org_slug_id': client_info['org_slug_id']})
        if not org_details:
            raise HTTPException(status_code=404, detail=localization.EXCEPTION_ORGANISATION_NOT_FOUND)

    await validate_city_state_and_country_in_db(params.billing_address)

    if params.company_logo:
        await storage.verify_blob(params.company_logo, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        company_logo = await storage.generate_download_url(params.company_logo, False)
        input_data['company_logo'] = company_logo

    org_details_to_update = OrganisationUpdateDB(**input_data).model_dump(exclude_none=True, exclude_defaults=True)

    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(
                Collections.ORGANIZATION,
                data_filter={'org_slug_id': client_info['org_slug_id'] if not is_new_org else str(ObjectId())},
                update={'$set': org_details_to_update},
                upsert=True,
                session=session,
            )

    return {'message': 'Organisation details updated successfully'}


async def get_organisation_details(token: dict[str, Any]):
    user_id = token['user_id']

    client_invitation = await core_service.read_one(
        Collections.FLEXTERN_INVITATION,
        data_filter={
            'invitee.user_id': user_id,
            'invitation_type': {
                '$in': [
                    enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE,
                    enums.FlexternInvitationType.FLEXTERN_CLIENT,
                    enums.OrganisationUserRole.CORPORATE_ADMIN,
                    enums.OrganisationUserRole.DEPARTMENT_ADMIN,
                    enums.OrganisationUserRole.PROJECT_ADVISOR,
                ]
            },
        },
    )

    if not client_invitation:
        raise HTTPException(status_code=404, detail='Client invitation not found')

    aggregation: list[dict[str, Any]] = [
        {'$match': {'org_slug_id': client_invitation['org_slug_id']}},
        {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'billing_address.country', 'foreignField': '_id', 'as': 'billing_country_details'}},
        {'$unwind': {'path': '$billing_country_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.STATES, 'localField': 'billing_address.state', 'foreignField': '_id', 'as': 'billing_state_details'}},
        {'$unwind': {'path': '$billing_state_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.CITIES, 'localField': 'billing_address.city', 'foreignField': '_id', 'as': 'billing_city_details'}},
        {'$unwind': {'path': '$billing_city_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.COMPANY_INDUSTRIES, 'localField': 'company_industry', 'foreignField': '_id', 'as': 'industry_details'}},
        {'$unwind': {'path': '$industry_details', 'preserveNullAndEmptyArrays': True}},
        {'$unwind': {'path': '$office_address', 'preserveNullAndEmptyArrays': True}},  # Unwind the office_address array
        {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'office_address.country', 'foreignField': '_id', 'as': 'country_details'}},
        {'$unwind': {'path': '$country_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.STATES, 'localField': 'office_address.state', 'foreignField': '_id', 'as': 'state_details'}},
        {'$unwind': {'path': '$state_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.CITIES, 'localField': 'office_address.city', 'foreignField': '_id', 'as': 'city_details'}},
        {'$unwind': {'path': '$city_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.COMPANY_INDUSTRIES, 'localField': 'company_industry', 'foreignField': '_id', 'as': 'industry_details'}},
        {'$unwind': {'path': '$industry_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$project': {
                '_id': 1,
                'org_slug_id': 1,
                'sub-domain': 1,
                'company_name': 1,
                'company_tagline': 1,
                'company_strength': 1,
                'company_logo': 1,
                'social_links': 1,
                'updated_at': 1,
                'office_address.street_address': 1,
                'office_address.zip_code': 1,
                'office_address.building_number': 1,
                'office_address.country': {'_id': '$country_details._id', 'name': '$country_details.name'},
                'office_address.state': {'_id': '$state_details._id', 'name': '$state_details.name'},
                'office_address.city': {'_id': '$city_details._id', 'name': '$city_details.name'},
                'company_industry': {'_id': '$industry_details._id', 'name': '$industry_details.name'},
                'billing_address.street_address': 1,
                'billing_address.zip_code': 1,
                'billing_address.building_number': 1,
                'billing_address.country': {'_id': '$billing_country_details._id', 'name': '$billing_country_details.name'},
                'billing_address.state': {'_id': '$billing_state_details._id', 'name': '$billing_state_details.name'},
                'billing_address.city': {'_id': '$billing_city_details._id', 'name': '$billing_city_details.name'},
                'comapany_gst_number': 1,
            }
        },
    ]
    organisation_exists = await core_service.query_read(Collections.ORGANIZATION, aggregate=aggregation)
    if not organisation_exists:
        raise HTTPException(status_code=404, detail=localization.EXCEPTION_ORGANISATION_NOT_FOUND)

    return organisation_exists[0]
