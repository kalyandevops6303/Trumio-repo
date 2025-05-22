from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends

from app.response_schemas import talent_onboarding_response
from app.server.models.talent_info import FlexternInfoUpdateRequest, TalentInfoCreateRequest, TalentInfoUpdateRequest
from app.server.models.users import EmailVerifyRequest
from app.server.services import talent_onboarding
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.get(
    '/flextern/values', summary='Gets the all the account details for a flextern or trumio talent', responses=talent_onboarding_response.json_response_schemas['flextern_values_response_schema.json']
)
async def get_flextern_status(_token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Gets the all the account details for a flextern or trumio talent
    ### Args:
    _token (Depends(JWTAuthUser([enums.Role.TALENT]))): The authentication token for the user.
    ### Returns:
    - A dictionary containing the status code and the data returned.
    """

    data = await talent_onboarding.get_flextern_status(_token['user_id'])

    return {'status': 'SUCCESS', 'data': data}


@router.post('/flextern/institute/email/verify', summary='Verifies an OTP for email verification and creates a user in database', deprecated=True)
async def verify_email_otp(request: Annotated[EmailVerifyRequest, Body()], _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Verifies an OTP for email verification and creates a user in database.

    ### Args:
    - **request**: The request payload containing email and OTP.
    - **user_agent**: The user agent information of the request.
    ### Returns:
    - A dictionary containing the status code and the data returned after verifying the OTP.
    """

    data = await talent_onboarding.verify_institute_email_otp_handler(request, _token['user_id'])

    return {'status': 'SUCCESS', 'data': data}


@router.post(
    '/talent/account-details', summary='Creates a new account for a Talent type user', responses=talent_onboarding_response.json_response_schemas['talent_account_details_response_schema.json']
)
async def create_talent_account(params: TalentInfoCreateRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Creates a new account for a Talent type user.

    Args:
        params (TalentInfoCreateRequest): The parameters containing the information for creating the Talent account.
        _token (Depends(JWTAuthUser([enums.Role.TALENT]))): The authentication token for the user.

    Returns:
        dict[str, Any]: A dictionary containing the data and status of the account creation.
    """
    data = await talent_onboarding.create_talent_account(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/talent/profile-details', summary='Updates a user profile details', deprecated=True)
async def update_talent_profile_details(params: TalentInfoUpdateRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Update a talent's profile details.
    Args:
        params (TalentInfoUpdateRequest): The updated profile details.
        _token: The JWT token for authentication.
    Returns:
        dict[str, Any]: The updated profile details along with the status.
    """
    data = await talent_onboarding.update_talent_profile_details(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


@router.put('/flextern/profile-details', summary='Updates a user profile details', responses=talent_onboarding_response.json_response_schemas['flextern_profile_response_schema.json'])
async def update_flextern_talent_profile_details(params: FlexternInfoUpdateRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Update a talent's profile details.
    Args:
        params (TalentInfoUpdateRequest): The updated profile details.
        _token: The JWT token for authentication.
    Returns:
        dict[str, Any]: The updated profile details along with the status.
    """
    data = await talent_onboarding.update_flextern_profile_details(params, _token)
    return {'data': data, 'status': 'SUCCESS'}


# @router.get('/user/details', summary='Get user details')
# async def get_user_details(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
#     """
#     Get user details.

#     This function retrieves the details of a user. It requires the user's token for authentication.

#     Args:
#     - `_token` (Depends): The user's token for authentication. Defaults to `JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT])`.

#     Returns:
#     - dict[str, Any]: A dictionary containing the user's details and the status of the operation.
#     """
#     user_id = _token['user_id']
#     user_type = _token['user_type']

#     data = await talent_onboarding.get_user_details(user_id, user_type)

#     return {'data': data, 'status': 'SUCCESS'}


# @router.get('/user/profile-percentage', summary='Get user profile percentage')
# async def get_user_profile_percentage(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
#     """
#     Get user profile percentage.

#     Args:
#         _token (Depends): The JWT token containing user information. Defaults to JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]).

#     Returns:
#         dict[str, Any]: A dictionary containing the user profile percentage data and status.
#     """
#     user_id = _token['user_id']
#     user_type = _token['user_type']

#     data = await talent_onboarding.get_user_profile_percentage(user_id, user_type)

#     return {'data': data, 'status': 'SUCCESS'}


# @router.post('/user/checkpoint/complete', summary='Set user checkpoint to complete')
# async def set_checkpoint_to_complete(_token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
#     """
#     Set user checkpoint to complete.

#     Args:
#         _token: The JWT token for authentication. (default = Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT])))

#     Returns:
#         dict[str, Any]: A dictionary containing the data and status of the operation.
#     """
#     user_id = _token['user_id']
#     data = await talent_onboarding.set_checkpoint_to_complete(user_id)

#     return {'data': data, 'status': 'SUCCESS'}


# @router.post('/user/report', summary='Report a user')
# async def report_user(params: UserReportRequest, _token=Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT]))) -> dict[str, Any]:
#     """
#     Report a user.

#     Args:
#         params (UserReportRequest): The user ID and reason for reporting.
#         _token: The JWT token for authentication. (default = Depends(JWTAuthUser([enums.Role.TALENT, enums.Role.CLIENT])))

#     Returns:
#         dict[str, Any]: A dictionary containing the data and status of the operation.
#     """
#     data = await talent_onboarding.report_user(_token, params)

#     return {'data': data, 'status': 'SUCCESS'}
