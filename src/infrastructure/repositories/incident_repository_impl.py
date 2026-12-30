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
            created_by=model.created_by,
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
            created_by=incident.created_by,
        )
        self._session.add(model)
        await self._session.commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def list(
        self,
        severity: IncidentSeverity | None = None,
        status: IncidentStatus | None = None,
    ) -> list[Incident]:
        stmt = select(IncidentModel)
        if severity is not None:
            stmt = stmt.where(IncidentModel.severity == severity)
        if status is not None:
            stmt = stmt.where(IncidentModel.status == status)
        stmt = stmt.order_by(IncidentModel.created_at.desc())

        result = await self._session.execute(stmt)
        rows = result.scalars().all()
        return [self._to_entity(row) for row in rows]

    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        result = await self._session.execute(
            select(IncidentModel).where(IncidentModel.id == incident_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def update(self, incident: Incident) -> Incident:
        result = await self._session.execute(
            select(IncidentModel).where(IncidentModel.id == incident.id)
        )
        model = result.scalar_one_or_none()
        if model is None:
            raise ValueError(f"IncidentModel not found: {incident.id}")

        model.title = incident.title
        model.service = incident.service
        model.environment = incident.environment
        model.severity = incident.severity
        model.status = incident.status
        model.error_log = incident.error_log
        model.created_by = incident.created_by

        await self._session.commit()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def delete(self, incident_id: UUID) -> None:
        result = await self._session.execute(
            select(IncidentModel).where(IncidentModel.id == incident_id)
        )
        model = result.scalar_one_or_none()
        if model is not None:
            await self._session.delete(model)
            await self._session.commit()
