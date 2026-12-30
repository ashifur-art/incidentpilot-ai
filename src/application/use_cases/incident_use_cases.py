from uuid import UUID

from application.dtos.incident_dtos import IncidentCreateDTO, IncidentResponseDTO, IncidentUpdateDTO
from application.interfaces.incident_repository import IncidentRepository
from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.exceptions.incident_exceptions import IncidentNotFoundError


class IncidentUseCases:
    def __init__(self, repository: IncidentRepository) -> None:
        self._repo = repository

    async def create_incident(self, payload: IncidentCreateDTO) -> IncidentResponseDTO:
        incident = Incident(
            title=payload.title,
            service=payload.service,
            environment=payload.environment,
            severity=payload.severity,
            error_log=payload.error_log,
        )
        created = await self._repo.create(incident)
        return IncidentResponseDTO.model_validate(created)

    async def get_incident(self, incident_id: UUID) -> IncidentResponseDTO:
        incident = await self._repo.get_by_id(incident_id)
        if incident is None:
            raise IncidentNotFoundError(str(incident_id))
        return IncidentResponseDTO.model_validate(incident)

    async def list_incidents(
        self,
        *,
        severity: IncidentSeverity | None = None,
        status: IncidentStatus | None = None,
    ) -> list[IncidentResponseDTO]:
        incidents = await self._repo.list_all(severity=severity, status=status)
        return [IncidentResponseDTO.model_validate(item) for item in incidents]

    async def update_incident(
        self,
        incident_id: UUID,
        payload: IncidentUpdateDTO,
    ) -> IncidentResponseDTO:
        incident = await self._repo.get_by_id(incident_id)
        if incident is None:
            raise IncidentNotFoundError(str(incident_id))

        incident.update_details(
            title=payload.title,
            severity=payload.severity,
            error_log=payload.error_log,
        )
        if payload.status is not None:
            incident.transition_status(payload.status)

        updated = await self._repo.update(incident)
        return IncidentResponseDTO.model_validate(updated)

    async def delete_incident(self, incident_id: UUID) -> None:
        deleted = await self._repo.delete(incident_id)
        if not deleted:
            raise IncidentNotFoundError(str(incident_id))
