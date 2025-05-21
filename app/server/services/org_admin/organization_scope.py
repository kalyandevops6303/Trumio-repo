from collections import defaultdict
from typing import Any, Optional

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorClientSession

import app.server.database.core_data as core_service
from app.server.models.org_admin.organization_scope import AssignedEntity, CreateUserOrganizationScopeDB, CreateUserOrganizationScopeHistoryDB
from app.server.static import enums
from app.server.static.collections import Collections


# pylint: disable=too-many-locals
async def _bulk_validate_org_unit_assignments(assignments: dict[tuple[str, str], dict[str, Any]], session: Optional[AsyncIOMotorClientSession] = None):
    entity_ids = [key[1] for key in assignments.keys()]
    entity_types = list({key[0] for key in assignments.keys()})

    existing_users = await core_service.read_many(Collections.USERS, {'_id': {'$in': entity_ids}, 'is_deleted': False}, session=session)
    existing_user_ids = {user['_id'] for user in existing_users}

    missing_user_ids = set(entity_ids) - existing_user_ids
    if missing_user_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'Users not found for IDs: {", ".join(missing_user_ids)}')

    # Collect all org_units together by type
    org_units_by_type = defaultdict(set)
    for data in assignments.values():
        for org_unit in data['org_units']:
            org_units_by_type[org_unit.unit_type].add(org_unit.unit_id)

    # Validate active org units
    existing_active_org_units = {}
    for unit_type, unit_ids in org_units_by_type.items():
        query = {'_id': {'$in': list(unit_ids)}, 'status': enums.OrganizationUnitStatus.ACTIVE}
        results = await core_service.read_many(unit_type, query, session=session)
        for result in results:
            existing_active_org_units[(unit_type, result['_id'])] = result

    # Fetch all existing user org assignments
    existing_scope_query = {
        'assigned_to.entity_id': {'$in': entity_ids},
        'assigned_to.entity_type': {'$in': entity_types},
        'status': enums.OrganizationUnitStatus.ACTIVE,
        '$or': [{'org_unit.unit_type': org_unit.unit_type, 'org_unit.unit_id': org_unit.unit_id} for data in assignments.values() for org_unit in data['org_units']],
    }
    if existing_scope_query['$or']:
        existing_scopes = await core_service.read_many(Collections.USER_ORGANIZATION_SCOPE, existing_scope_query, session=session)
    else:
        existing_scopes = []

    user_org_assignments_map = defaultdict(set)
    for scope in existing_scopes:
        key = (scope['assigned_to']['entity_type'], scope['assigned_to']['entity_id'])
        user_org_assignments_map[key].add((scope['org_unit']['unit_type'], scope['org_unit']['unit_id']))

    return existing_active_org_units, user_org_assignments_map


# pylint: disable=too-many-locals
async def create_user_org_assignments_bulk(assignments: dict[tuple[str, str], dict[str, Any]], session: Optional[AsyncIOMotorClientSession] = None):
    """
    assignments: Dict[
        (entity_type, entity_id),
        {
            "assigned_to": AssignedEntity,
            "org_units": list[OrganizationUnit],
            "assigned_by": AssignedEntity,
            "org_slug_id": str
        }
    ]
    """
    existing_active_org_units, user_org_assignments_map = await _bulk_validate_org_unit_assignments(assignments, session)

    new_assignments = []
    assignment_history = []
    for (entity_type, entity_id), data in assignments.items():
        org_units = data['org_units']
        assigned_by = data['assigned_by']
        org_slug_id = data['org_slug_id']

        for org_unit in org_units:
            org_unit_key = (org_unit.unit_type, org_unit.unit_id)

            if org_unit_key not in existing_active_org_units:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'{org_unit.unit_type} not found with id {org_unit.unit_id}')

            if org_unit_key in user_org_assignments_map.get((entity_type, entity_id), set()):
                continue

            new_assignments.append(
                CreateUserOrganizationScopeDB(
                    assigned_to=AssignedEntity(entity_id=entity_id, entity_type=enums.Entities[entity_type]),
                    org_unit=org_unit,
                    assigned_by=assigned_by,
                    status=enums.OrganizationUnitStatus.ACTIVE,
                    org_slug_id=org_slug_id,
                ).model_dump()
            )
            assignment_history.append(
                CreateUserOrganizationScopeHistoryDB(
                    assigned_to=AssignedEntity(entity_id=entity_id, entity_type=enums.Entities[entity_type]),
                    org_unit=org_unit,
                    assigned_by=assigned_by,
                    status=enums.OrganizationUnitHistoryStatus.ASSIGNED,
                    org_slug_id=org_slug_id,
                ).model_dump()
            )

    if new_assignments:
        await core_service.create_many(Collections.USER_ORGANIZATION_SCOPE, new_assignments, session=session)

    if assignment_history:
        await core_service.create_many(Collections.USER_ORGANIZATION_SCOPE_HISTORY, assignment_history, session=session)
