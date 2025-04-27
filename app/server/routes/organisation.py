from typing import Any

from fastapi import APIRouter, Depends

from app.server.models.organisation import OrganisationCreateRequest, OrganisationDetailsRequest, OrganisationUpdateDB
from app.server.services import organisation
from app.server.static.enums import Role
from app.server.utils.token_util import JWTAuthUser

router = APIRouter()


@router.post('/organisation/create', summary='Create organisation')
async def create_organisation(params: OrganisationCreateRequest, _token=Depends(JWTAuthUser([Role.SUPER_ADMIN]))) -> dict[str, Any]:
    """
    Create a new organisation.
    Args:
        params (OrganisationCreateRequest): The organisation details to create.
        _token (JWTAuthUser): The authentication token.
    Returns:
        dict[str, Any]: The response data and status.
    """
    data = await organisation.update_organisation_details(OrganisationUpdateDB(**params.model_dump()), _token, is_new_org=True)
    return {'status': 'SUCCESS', 'data': data}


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
