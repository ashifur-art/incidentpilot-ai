from abc import ABC, abstractmethod
from uuid import UUID

from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus


class IncidentRepository(ABC):
    @abstractmethod
    async def create(self, incident: Incident) -> Incident:
        raise NotImplementedError

    @abstractmethod
    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        raise NotImplementedError

    @abstractmethod
    async def list_all(
        self,
        *,
        severity: IncidentSeverity | None = None,
        status: IncidentStatus | None = None,
    ) -> list[Incident]:
        raise NotImplementedError

    @abstractmethod
    async def update(self, incident: Incident) -> Incident:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, incident_id: UUID) -> bool:
        raise NotImplementedError
