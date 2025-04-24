from collections import defaultdict

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
from app.server.models.organization_scope import AssignedEntity, CreateUserOrganizationScopeDB, OrganizationUnit
from app.server.static import enums, localization
from app.server.static.collections import Collections


async def _validate_org_unit_assignment(org_units: list[OrganizationUnit], assigned_to: AssignedEntity):
    existing_user = await core_service.read_one(Collections.USERS, {'_id': assigned_to.entity_id})
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_USER_NOT_FOUND)

    org_units_by_type = defaultdict(set)
    for org_unit in org_units:
        org_units_by_type[org_unit.unit_type].add(org_unit.unit_id)

    existing_active_org_units = {}
    for unit_type, unit_ids in org_units_by_type.items():
        query = {'_id': {'$in': list(unit_ids)}, 'status': enums.OrganizationUnitStatus.ACTIVE}
        results = await core_service.read_many(unit_type, query)
        for result in results:
            existing_active_org_units[(unit_type, result['_id'])] = result

    existing_scope_query = {
        'assigned_to.entity_id': assigned_to.entity_id,
        'assigned_to.entity_type': assigned_to.entity_type,
        'status': enums.OrganizationUnitStatus.ACTIVE,
        '$or': [{'org_unit.unit_type': unit.unit_type, 'org_unit.unit_id': unit.unit_id} for unit in org_units],
    }
    existing_scopes = await core_service.read_many(Collections.USER_ORGANIZATION_SCOPE, existing_scope_query)
    existing_user_org_assignments = {(scope['org_unit']['unit_type'], scope['org_unit']['unit_id']) for scope in existing_scopes}
    return existing_user_org_assignments, existing_active_org_units


async def create_user_org_assignments(
    assigned_to: AssignedEntity, org_units: list[OrganizationUnit], org_slug_id: str, assigned_by: AssignedEntity = AssignedEntity(entity_type='SYSTEM', entity_id='')
):
    existing_user_org_assignments, existing_active_org_units = await _validate_org_unit_assignment(org_units, assigned_to)

    new_assignments = []

    for org_unit in org_units:
        org_unit_key = (org_unit.unit_type, org_unit.unit_id)

        if org_unit_key not in existing_active_org_units:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'{org_unit.unit_type} not found with id {org_unit.unit_id}')

        if org_unit_key in existing_user_org_assignments:
            continue

        new_assignments.append(
            CreateUserOrganizationScopeDB(assigned_to=assigned_to, org_unit=org_unit, assigned_by=assigned_by, status=enums.OrganizationUnitStatus.ACTIVE, org_slug_id=org_slug_id).model_dump()
        )

    if new_assignments:
        await core_service.create_many(Collections.USER_ORGANIZATION_SCOPE, new_assignments)
