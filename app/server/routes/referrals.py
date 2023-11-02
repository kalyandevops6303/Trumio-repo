from typing import Any

from fastapi import APIRouter, Body, Depends

from app.server.services import referrals
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/referrals', summary='Creates referrals for rewards.')
async def create_referrals_handler(
    redirect_url: str = Body(default=''), emails: list[str] = Body(default=[], embed=True), token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))
) -> dict[str, Any]:
    """
    Creates referrals for rewards.

    ### Args:
    - **redirect_url**: A string representing the redirect URL. Default is an empty string.
    - **emails**: A list of strings representing the emails. Default is an empty list.
    - **token**: A JWT token representing the authentication token.

    ### Returns:
    - **dict**: A dictionary with keys 'status' and 'data'. 'status' is a string representing the status of the operation,
    and 'data' is a dictionary representing the data returned by the operation.
    """

    data = await referrals.create_referral_invitations(redirect_url, emails, token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/referrals/validation', summary='Validates a referral by token.')
async def validate_referral_token_handler(referral_token: str) -> dict[str, Any]:
    """
    Validates a referral by token.

    ### Args:
    - **referral_token**: The token used to validate the referral.
    ### Returns:
    - **dict**: A dictionary containing the status and data of the validation.
    """

    data = await referrals.validate_referral_token(referral_token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/referrals', summary='Gets all the referrals sent by a user.')
async def get_referrals_handler(page: int = 1, page_size: int = 10, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Gets all the referrals sent by a user.

    ### Args:
    - **token**: The JWT authentication token for the user.
    ### Returns:
    - **dict**: A dictionary containing the status of the operation and the data retrieved.
    """

    data = await referrals.get_referrals(page, page_size, token)

    return {'status': 'SUCCESS', 'data': data}


@router.put('/referrals/amount', summary='Updates the referral based on the token.')
async def update_referral_amount_handler(amount: float, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Updates the referral based on the token.

    ### Args:
    - **amount**: The amount to update the referral with.
    - **token**: The JWT authentication token.
    ### Returns:
    - **dict**: A dictionary containing the status and data of the update.
    """

    data = await referrals.update_referral_amount(amount, token)

    return {'status': 'SUCCESS', 'data': data}


@router.get('/referrals/amount')
async def total_referral_amount_handler(token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> dict[str, Any]:
    """
    Gets the total referral amount.

    ### Args:
    - **token**: The JWT authentication token.
    ### Returns:
    - **dict**: A dictionary containing the status and data of the update.
    """

    data = await referrals.get_total_referral_amount(token)

    return {'status': 'SUCCESS', 'data': data}


@router.put('/referrals/conversion', summary='Updates the referral based on the token.')
async def convert_referral_handler(
    referral_id: str, referral_invitation_type: enums.ReferralInvitationType, email: str, token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))
) -> dict[str, Any]:
    """
    Updates the referral based on the ID.

    ### Args:
    - **referral_id**: The referral ID to update the referral with.
    - **referral_invitation_type**: The type of the referral.
    - **email**: The email of the user to whom the referral is being converted.
    - **token**: The JWT authentication token.
    ### Returns:
    - **dict**: A dictionary containing the status and data of the update.
    """

    data = await referrals.convert_referral(referral_id, referral_invitation_type, email, token)

    return {'status': 'SUCCESS', 'data': data}
