from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from application.interfaces.incident_repository import IncidentRepository
from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from infrastructure.database.models import IncidentModel


class IncidentRepositoryImpl(IncidentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_entity(model: IncidentModel) -> Incident:
        return Incident(
            id=model.id,
            title=model.title,
            service=model.service,
            environment=model.environment,
            severity=model.severity,
            status=model.status,
            error_log=model.error_log,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def create(self, incident: Incident) -> Incident:
        model = IncidentModel(
            id=incident.id,
            title=incident.title,
            service=incident.service,
            environment=incident.environment,
            severity=incident.severity,
            status=incident.status,
            error_log=incident.error_log,
            created_at=incident.created_at,
            updated_at=incident.updated_at,
        )
        self._session.add(model)
        await self._session.commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        stmt = select(IncidentModel).where(IncidentModel.id == incident_id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def list_all(
        self,
        *,
        severity: IncidentSeverity | None = None,
        status: IncidentStatus | None = None,
    ) -> list[Incident]:
        stmt = select(IncidentModel).order_by(IncidentModel.created_at.desc())
        if severity is not None:
            stmt = stmt.where(IncidentModel.severity == severity)
        if status is not None:
            stmt = stmt.where(IncidentModel.status == status)
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def update(self, incident: Incident) -> Incident:
        stmt = select(IncidentModel).where(IncidentModel.id == incident.id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return incident

        model.title = incident.title
        model.service = incident.service
        model.environment = incident.environment
        model.severity = incident.severity
        model.status = incident.status
        model.error_log = incident.error_log
        model.updated_at = incident.updated_at

        await self._session.commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def delete(self, incident_id: UUID) -> bool:
        stmt = select(IncidentModel).where(IncidentModel.id == incident_id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return False
        await self._session.delete(model)
        await self._session.commit()
        return True
