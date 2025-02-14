# mypy: ignore-errors
# pylint: skip-file

import asyncio
from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.models.rewards import CreateReferralConversionDB, CreateReferralInvitationDB, ReferralFrom, ReferralTo
from app.server.services.validations import check_user
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, template_util, token_util
from app.server.vendor.email import send_email

# ========================================
# Primary Functions
# ========================================


async def create_referral_invitations(redirect_url: str, emails: list[str], token: dict[str, Any]):
    """
    Create referrals for a list of emails and send invitation emails.

    Args:
        redirect_url (str): The URL to redirect the user after accepting the invitation.
        emails (list[str]): A list of email addresses to send the invitations to.
        token (dict[str, Any]): A dictionary containing the user's token information.
    Returns:
        str: A message indicating the success or failure of the referral creation process.
    """

    all_referrals = []
    existing_user = await check_user(token['user_id'])
    head_message = 'Referral'
    body_message = 'You have been invited to join Trumio!'
    referral_link = ''

    if emails:
        for email in emails:
            is_user = await core_service.read_one(Collections.USERS, data_filter={'email': email, 'is_deleted': False})
            if not is_user:
                # Making the previous referral invites 'INACIVE'.
                # await core_service.update_many(
                #     Collections.RE,
                #     data_filter={'referral_from.user_id': existing_user['_id'], 'referral_to.email': email, 'status': enums.ReferralStatus.INVITED.value, 'is_deleted': False},
                #     update={'$set': {'status': enums.ReferralStatus.INACTIVE.value}},
                # )
                referral = CreateReferralInvitationDB(
                    referral_from=ReferralFrom(user_id=existing_user['_id'], user_type=existing_user['user_type']).model_dump(),
                    referral_to=ReferralTo(email=email).model_dump(),
                    # min_validity=date_utils.get_timestamp(timedelta(days=180)),
                    # The max validity is taken as an approximation of 2 years.
                    # Since there is no year field in timedelta.
                    # max_validity=date_utils.get_timestamp(timedelta(weeks=104)),
                    redirect_url=redirect_url,
                ).model_dump()
                all_referrals.append(referral)
    else:
        return 'No emails were provided!'

    if all_referrals:
        result = await core_service.create_many(Collections.REFERRAL_INVITATIONS, all_referrals)
        for _id in result['ids']:
            existing_referral = await core_service.read_one(Collections.REFERRAL_INVITATIONS, data_filter={'_id': _id, 'is_deleted': False})
            jwt_token, _expires_at = token_util.create_jwt_token(payload=existing_referral, expires_delta=timedelta(minutes=config.REFERRAL_INVITATION_VALIDITY))
            referral_link = f'{redirect_url}?referral_token={jwt_token}'
            template_body = await template_util.get_template('app/server/templates/referrals.html', body_message=body_message, referral_link=referral_link)
            asyncio.create_task(send_email(recipients=[existing_referral['referral_to']['email']], subject=head_message, body=template_body, is_html=True))
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='No referrals were created, as all emails provided are already registered.')

    return 'Referral(s) have been created successfully!'


async def validate_referral_token(referral_token: str):
    """
    Validates a referral token.

    Args:
        referral_token (str): The token to be validated.
    Returns:
        dict[str, Any]: The decoded data from the token.
    """
    try:
        decoded_data = token_util.verify_jwt_token(referral_token)
    except:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_TOKEN_EXPIRED)

    return decoded_data


async def get_referrals(page: int, page_size: int, token: str):
    """
    Get the referral amount for a user.

    Args:
        amount (float): The amount to be added to the referral amount.
        token (str): The user token.

    Returns:
        str: A string indicating the success of the operation.
    """
    existing_user = await check_user(token['user_id'])
    referral_query: list[dict[str, Any]] = [
        {'$lookup': {'from': Collections.CLIENT_INFO, 'localField': 'referral_to.user_id', 'foreignField': 'user_id', 'as': 'referral_to.client_details'}},
        {'$unwind': {'path': '$referral_to.client_details', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.TALENT_INFO, 'localField': 'referral_to.user_id', 'foreignField': 'user_id', 'as': 'referral_to.talent_details'}},
        {'$unwind': {'path': '$referral_to.talent_details', 'preserveNullAndEmptyArrays': True}},
        {
            '$match': {
                'referral_from.user_id': existing_user['_id'],
                'status': {'$in': [enums.ReferralStatus.INACTIVE.value, enums.ReferralStatus.EXPIRED.value, enums.ReferralStatus.ACTIVE.value]},
                'is_deleted': False,
            }
        },
        {
            '$project': {
                '_id': 1,
                'amount': 1,
                'status': 1,
                'referral_to.user_id': 1,
                'referral_to.user_type': 1,
                'referral_to.email': 1,
                'referral_to.joined_date': 1,
                'referral_to.client_details.first_name': 1,
                'referral_to.client_details.last_name': 1,
                'referral_to.client_details.image_uri': 1,
                'referral_to.talent_details.first_name': 1,
                'referral_to.talent_details.last_name': 1,
                'referral_to.talent_details.image_uri': 1,
                'referral_from': 1,
            }
        },
    ]

    return await core_service.query_read(Collections.REFERRAL_CONVERSIONS, aggregate=referral_query, page=page, page_size=page_size, paging_data=True)


# @todo amount should be updated from the backend.
async def update_referral_amount(amount: float, token: str):
    """
    Update the referral amount for a user.

    Args:
        amount (float): The amount to be added to the referral amount.
        token (str): The user token.
    Returns:
        str: A string indicating the success of the update.
    """
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id'], 'is_deleted': False})
    existing_referral = await core_service.read_one(
        Collections.REFERRAL_CONVERSIONS, data_filter={'referred_to.user_id': existing_user['_id'], 'status': enums.ReferralStatus.ACTIVE.value, 'is_deleted': False}
    )
    if not existing_referral:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_REFERRAL_NOT_FOUND)
    existing_referral['amount'] += amount
    await core_service.update_one(Collections.REFERRAL_CONVERSIONS, data_filter={'_id': existing_referral['_id']}, update={'$set': existing_referral})

    return 'The referral amount has been updated successfully!'


async def get_total_referral_amount(token: dict[str, Any]):
    """
    Retrieves the total referral amount for a given user.

    Args:
        token (dict[str, Any]): A dictionary containing
        the user's token information.
    Returns:
        int: The total referral amount for the user.
    """
    existing_user = await check_user(token['user_id'])
    existing_referral = await core_service.read_one(
        Collections.REFERRAL_CONVERSIONS,
        data_filter={'referred_to.user_id': existing_user['_id'], 'status': {'$in': [enums.ReferralStatus.ACTIVE.value, enums.ReferralStatus.EXPIRED.value]}, 'is_deleted': False},
    )
    if not existing_referral:
        return {'total_referral_amount': 0}

    return {'total_referral_amount': existing_referral['amount']}


async def convert_referral(referral_id: str, referral_invitation_type: enums.ReferralInvitationType, email: str, token: str):
    """
    Converts a referral to active state for a given referral ID, user ID, user type, and token.

    Args:
        referral_id (str): The ID of the referral to convert.
        email (str): The email of the user to whom the referral is being converted.
        token (str): The token used for authentication.
    Returns:
        str: A string indicating the success of the referral conversion.
    """

    current_date_in_epochs = date_utils.get_current_timestamp()
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'_id': token['user_id'], 'is_deleted': False})

    existing_referral = await core_service.read_one(Collections.REFERRAL_INVITATIONS, data_filter={'_id': referral_id, 'is_deleted': False})
    if not existing_referral:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_REFERRAL_NOT_FOUND)

    if existing_referral['referral_to']['email'] != email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid email for the referral!')

    # expiry_condition_1 = current_date_in_epochs > existing_referral['min_validity'] and existing_referral['amount'] < 1
    # expiry_condition_2 = current_date_in_epochs > existing_referral['max_validity']
    # if any([expiry_condition_1, expiry_condition_2]):
    #     await core_service.update_one(Collections.REFERRALS, data_filter={'_id': existing_referral['_id']}, update={'$set': {'status': enums.ReferralStatus.EXPIRED.value}})
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='The referral has been expired!')

    # if existing_referral['status'] != enums.ReferralStatus.INVITED.value:
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='The referral is invalid!')

    existing_referral['referral_to']['user_id'] = existing_user['_id']
    existing_referral['referral_to']['user_type'] = existing_user['user_type']
    existing_referral['referral_to']['joined_date'] = current_date_in_epochs
    referral_conversion = CreateReferralConversionDB(
        referral_from=existing_referral['referral_from'],
        referral_to=existing_referral['referral_to'],
        min_validity=date_utils.get_timestamp(timedelta(days=180)),
        max_validity=date_utils.get_timestamp(timedelta(weeks=104)),
        status=enums.ReferralStatus.ACTIVE.value,
        invitation_type=referral_invitation_type,
    )

    await core_service.create_one(Collections.REFERRAL_CONVERSIONS, referral_conversion.model_dump())

    return 'The referral has been converted successfully!'
