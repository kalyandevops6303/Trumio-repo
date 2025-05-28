from collections import defaultdict
from typing import Any, Optional, TypedDict

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorClientSession
from pymongo import UpdateOne

import app.server.database.core_data as core_service
from app.server.models.org_admin.organization_scope import AssignedEntity, CreateUserOrganizationScopeHistoryDB, OrganizationUnit
from app.server.services.validations import get_enum_value
from app.server.static import enums
from app.server.static.collections import Collections


# Type definitions for assignment data
class AssignmentMap(TypedDict):
    assigned_to: AssignedEntity
    org_units: list[OrganizationUnit]
    assigned_by: AssignedEntity
    org_slug_id: str


UserEntity = tuple[str, str]
AssignmentType = dict[UserEntity, AssignmentMap]
# Dict of user entity to set of already assigned org units
UserOrgAssignmentMap = dict[UserEntity, set[tuple[enums.OrganizationUnitType, str]]]
ExistingOrgUnitsMap = dict[tuple[enums.OrganizationUnitType, str], dict[str, Any]]


# pylint: disable=too-many-locals
async def _bulk_validate_org_unit_assignments(assignments: AssignmentType, session: Optional[AsyncIOMotorClientSession] = None) -> tuple[ExistingOrgUnitsMap, UserOrgAssignmentMap]:
    entity_ids: list[str] = [key[1] for key in assignments.keys()]
    entity_types: list[str] = list({key[0] for key in assignments.keys()})

    existing_users: list[dict[str, Any]] = await core_service.read_many(Collections.USERS, {'_id': {'$in': entity_ids}, 'is_deleted': False}, session=session)
    existing_user_ids: set[str] = {user['_id'] for user in existing_users}

    # Verify that all users exist in the db
    missing_user_ids: set[str] = set(entity_ids) - existing_user_ids
    if missing_user_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'Users not found for IDs: {", ".join(missing_user_ids)}')

    # Collect all org_units together by type
    org_units_by_type: dict[enums.OrganizationUnitType, set[str]] = defaultdict(set)
    for data in assignments.values():
        for org_unit in data['org_units']:
            org_units_by_type[org_unit.unit_type].add(org_unit.unit_id)

    # Validate active org units
    existing_active_org_units: ExistingOrgUnitsMap = {}
    for unit_type, unit_ids in org_units_by_type.items():
        query: dict[str, Any] = {'_id': {'$in': list(unit_ids)}}
        if unit_type != enums.OrganizationUnitType.PROJECT:
            query['status'] = enums.OrganizationUnitStatus.ACTIVE.value
        results: list[dict[str, Any]] = await core_service.read_many(unit_type, query, session=session)
        for result in results:
            existing_active_org_units[(unit_type, result['_id'])] = result

    # Fetch all existing user org assignments
    existing_scope_query = {'assigned_to.entity_id': {'$in': entity_ids}, 'assigned_to.entity_type': {'$in': entity_types}, 'status': enums.OrganizationUnitStatus.ACTIVE}
    existing_scopes = await core_service.read_many(Collections.USER_ORGANIZATION_SCOPE, existing_scope_query, session=session)

    user_org_assignments_map: UserOrgAssignmentMap = defaultdict(set)
    for scope in existing_scopes:
        entity_tuple = (scope['assigned_to']['entity_type'], scope['assigned_to']['entity_id'])
        user_org_assignments_map[entity_tuple].add((get_enum_value(enums.OrganizationUnitType, scope['org_unit']['unit_type']), scope['org_unit']['unit_id']))

    return existing_active_org_units, user_org_assignments_map


def _multiple_assignment_allowed(entity_type: str, org_unit_type: enums.OrganizationUnitType) -> bool:
    """
    Returns True if assignment of multiple org_unit_type is allowed for an entity_type
    """
    if org_unit_type == enums.OrganizationUnitType.DEPARTMENT:
        return False
    # Talents are not allowed for multiple cohort and project assignments
    if org_unit_type in [enums.OrganizationUnitType.COHORT, enums.OrganizationUnitType.PROJECT]:
        return entity_type != enums.Role.TALENT
    return False


# pylint: disable=too-many-locals
async def create_user_org_assignments_bulk(assignments: AssignmentType, session: Optional[AsyncIOMotorClientSession] = None):
    """
    Creates new org unit assignments along with assignment history for new org units.
    If multiple assignments of the same org unit type are not allowed for the entity type, then the previous assignment is deactivated
    along with the assignment history updates for unassigned org units.

    Args:
        assignments: Dict[
            (entity_type, entity_id),
            {
                "assigned_to": AssignedEntity,
                "org_units": list[OrganizationUnit],
                "assigned_by": AssignedEntity,
                "org_slug_id": str
            }
        ]

        session: Optional[AsyncIOMotorClientSession]

    Raises:
        HTTPException: If user is not found or org unit is not active or present in the db
    """
    existing_active_org_units, user_org_assignments_map = await _bulk_validate_org_unit_assignments(assignments, session)

    new_assignments: list[UpdateOne] = []
    assignment_history = []
    entity_id_to_org_unit_map: dict[tuple[str, str, str], set[tuple[enums.OrganizationUnitType, str]]] = defaultdict(set)

    for (entity_type, entity_id), data in assignments.items():
        org_units = data['org_units']
        assigned_by = data['assigned_by'].model_dump() if isinstance(data['assigned_by'], AssignedEntity) else data['assigned_by']
        org_slug_id = data['org_slug_id']

        for org_unit in org_units:
            org_unit_key: tuple[enums.OrganizationUnitType, str] = (org_unit.unit_type, org_unit.unit_id)

            # If org unit of this type has been previously assigned for the user and multiple assignments of this org unit type are not allowed for the entity type then skip it
            if org_unit.unit_type in entity_id_to_org_unit_map.get((entity_type, entity_id, org_slug_id), {}) and not _multiple_assignment_allowed(entity_type, org_unit.unit_type):
                continue

            # If org unit is not active, raise an error
            if org_unit_key not in existing_active_org_units:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'{org_unit.unit_type} not found with id {org_unit.unit_id}')

            # If org unit has already been assigned to the user, skip it
            if org_unit_key in user_org_assignments_map.get((entity_type, entity_id), set()):
                continue

            entity_id_to_org_unit_map[(entity_type, entity_id, org_slug_id)].add(org_unit_key)
            new_assignments.append(
                core_service.update_query(
                    data_filter={
                        'assigned_to.entity_id': entity_id,
                        'assigned_to.entity_type': get_enum_value(enums.Entities, entity_type),
                        'org_unit.unit_id': org_unit.unit_id,
                        'org_unit.unit_type': org_unit.unit_type,
                        'org_slug_id': org_slug_id,
                    },
                    update={'$set': {'status': enums.OrganizationUnitStatus.ACTIVE, 'assigned_by': assigned_by}},
                    upsert=True,
                )
            )
            assignment_history.append(
                CreateUserOrganizationScopeHistoryDB(
                    assigned_to=AssignedEntity(entity_id=entity_id, entity_type=get_enum_value(enums.Entities, entity_type)),
                    org_unit=org_unit,
                    assigned_by=assigned_by,
                    status=enums.OrganizationUnitHistoryStatus.ASSIGNED,
                    org_slug_id=org_slug_id,
                ).model_dump()
            )

    # Remove previous org unit associations for entities where multiple assignments are not allowed
    for (entity_type, entity_id, org_slug_id), org_unit_type_set in entity_id_to_org_unit_map.items():
        newly_assigned_org_unit_types: set[enums.OrganizationUnitType] = {org_unit_type for org_unit_type, _ in org_unit_type_set}
        existing_active_org_units = user_org_assignments_map.get((entity_type, entity_id), set())
        for org_unit_type, org_unit_id in existing_active_org_units:
            if org_unit_type in newly_assigned_org_unit_types and not _multiple_assignment_allowed(entity_type, org_unit_type):
                new_assignments.append(
                    core_service.update_query(
                        data_filter={
                            'assigned_to.entity_id': entity_id,
                            'assigned_to.entity_type': get_enum_value(enums.Entities, entity_type),
                            'org_unit.unit_id': org_unit_id,
                            'org_unit.unit_type': org_unit_type,
                            'org_slug_id': org_slug_id,
                        },
                        update={'$set': {'status': enums.OrganizationUnitStatus.INACTIVE}},
                    )
                )

                assignment_history.append(
                    CreateUserOrganizationScopeHistoryDB(
                        assigned_to=AssignedEntity(entity_id=entity_id, entity_type=get_enum_value(enums.Entities, entity_type)),
                        org_unit=OrganizationUnit(unit_id=org_unit_id, unit_type=get_enum_value(enums.OrganizationUnitType, org_unit_type)),
                        assigned_by=AssignedEntity(entity_type=enums.Entities.SYSTEM),
                        status=enums.OrganizationUnitHistoryStatus.UNASSIGNED,
                        org_slug_id=org_slug_id,
                    ).model_dump()
                )

    if new_assignments:
        await core_service.bulk_write(Collections.USER_ORGANIZATION_SCOPE, new_assignments, session=session)

    if assignment_history:
        await core_service.create_many(Collections.USER_ORGANIZATION_SCOPE_HISTORY, assignment_history, session=session)
