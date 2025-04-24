from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.organisation import OrganisationDetailsRequest
from app.server.services import organisation
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/organisation/details', summary='Update organisation details')
async def update_organisation_details(params: OrganisationDetailsRequest, _token=Depends(JWTAuthUser([Role.CLIENT]))) -> dict[str, Any]:
    """
    Update the organisation details.
    Args:
        params (OrganisationDetailsRequest): The organisation details to update.
        _token (JWTAuthUser): The authentication token.
    Returns:
        dict[str, Any]: The response data and status.
    """
    data = await organisation.update_organisation_details(params, _token)
    return {'status': 'SUCCESS', 'data': data}


@router.get('/organisation/details', summary='Get organisation details')
async def get_organisation_details(_token=Depends(JWTAuthUser([Role.CLIENT]))) -> dict[str, Any]:
    """
    Get the organisation details.
    Args:
        _token (JWTAuthUser): The authentication token.
    Returns:
        dict[str, Any]: The response data and status.
    """
    data = await organisation.get_organisation_details(_token)
    return {'status': 'SUCCESS', 'data': data}
