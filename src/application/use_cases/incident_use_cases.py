from datetime import datetime, timezone
from uuid import UUID, uuid4

from application.dtos.incident_dtos import IncidentCreateDTO, IncidentUpdateDTO
from application.interfaces.incident_repository import IncidentRepository
from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.enums.user_enums import UserRole
from domain.exceptions.incident_exceptions import (
    ForbiddenIncidentAccessError,
    IncidentNotFoundError,
)


class IncidentUseCases:
    def __init__(self, repo: IncidentRepository) -> None:
        self._repo = repo

    async def create_incident(
        self,
        payload: IncidentCreateDTO,
        *,
        created_by: UUID,
    ) -> Incident:
        now = datetime.now(timezone.utc)
        incident = Incident(
            id=uuid4(),
            title=payload.title,
            service=payload.service,
            environment=payload.environment,
            severity=payload.severity,
            status=IncidentStatus.OPEN,
            error_log=payload.error_log,
            created_by=created_by,
            created_at=now,
            updated_at=now,
        )
        return await self._repo.create(incident)

    async def list_incidents(
        self,
        severity: IncidentSeverity | None = None,
        status: IncidentStatus | None = None,
    ) -> list[Incident]:
        return await self._repo.list(severity=severity, status=status)

    async def get_incident(self, incident_id: UUID) -> Incident:
        incident = await self._repo.get_by_id(incident_id)
        if incident is None:
            raise IncidentNotFoundError(incident_id)
        return incident

    async def update_incident(
        self,
        incident_id: UUID,
        payload: IncidentUpdateDTO,
        *,
        actor_id: UUID,
        actor_role: UserRole,
    ) -> Incident:
        incident = await self.get_incident(incident_id)
        is_admin = actor_role == UserRole.ADMIN
        if not incident.can_modify(actor_id, is_admin=is_admin):
            raise ForbiddenIncidentAccessError(incident_id, actor_id)

        if payload.title is not None:
            incident.title = payload.title
        if payload.severity is not None:
            incident.severity = payload.severity
        if payload.status is not None:
            incident.status = payload.status
        if payload.error_log is not None:
            incident.error_log = payload.error_log
        incident.updated_at = datetime.now(timezone.utc)

        return await self._repo.update(incident)

    async def delete_incident(
        self,
        incident_id: UUID,
        *,
        actor_id: UUID,
        actor_role: UserRole,
    ) -> None:
        incident = await self.get_incident(incident_id)
        is_admin = actor_role == UserRole.ADMIN
        if not incident.can_modify(actor_id, is_admin=is_admin):
            raise ForbiddenIncidentAccessError(incident_id, actor_id)

        await self._repo.delete(incident_id)
