from uuid import UUID

from application.interfaces.ai_triage_service import AITriageService, TriageResult
from application.interfaces.incident_repository import IncidentRepository
from domain.exceptions.incident_exceptions import IncidentNotFoundError


class IncidentTriageUseCases:
    def __init__(
        self,
        repo: IncidentRepository,
        triage_service: AITriageService,
    ) -> None:
        self._repo = repo
        self._triage_service = triage_service

    async def triage_incident(self, incident_id: UUID) -> TriageResult:
        incident = await self._repo.get_by_id(incident_id)
        if incident is None:
            raise IncidentNotFoundError(incident_id)
        return await self._triage_service.triage_incident(incident)
