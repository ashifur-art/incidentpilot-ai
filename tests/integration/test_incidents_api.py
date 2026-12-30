from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from application.dtos.incident_dtos import IncidentCreateDTO, IncidentResponseDTO, IncidentUpdateDTO
from application.interfaces.incident_repository import IncidentRepository
from application.use_cases.incident_use_cases import IncidentUseCases
from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from presentation.api.v1.routers.incidents import get_incident_use_cases


class FakeIncidentRepository(IncidentRepository):
    def __init__(self) -> None:
        self._items: dict[UUID, Incident] = {}

    async def create(self, incident: Incident) -> Incident:
        self._items[incident.id] = incident
        return incident

    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        return self._items.get(incident_id)

    async def list_all(
        self,
        *,
        severity: IncidentSeverity | None = None,
        status: IncidentStatus | None = None,
    ) -> list[Incident]:
        items = list(self._items.values())
        if severity is not None:
            items = [i for i in items if i.severity == severity]
        if status is not None:
            items = [i for i in items if i.status == status]
        return items

    async def update(self, incident: Incident) -> Incident:
        self._items[incident.id] = incident
        return incident

    async def delete(self, incident_id: UUID) -> bool:
        return self._items.pop(incident_id, None) is not None


@pytest.mark.asyncio
async def test_incident_crud_flow():
    fake_repo = FakeIncidentRepository()

    def override_use_cases() -> IncidentUseCases:
        return IncidentUseCases(fake_repo)

    app.dependency_overrides[get_incident_use_cases] = override_use_cases
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Create
            create_res = await client.post(
                "/api/v1/incidents",
                json={
                    "title": "502 Bad Gateway",
                    "service": "payment-api",
                    "environment": "production",
                    "severity": "critical",
                    "error_log": "Database connection timeout.",
                },
            )
            assert create_res.status_code == 201
            created = create_res.json()
            incident_id = created["id"]

            # List
            list_res = await client.get("/api/v1/incidents")
            assert list_res.status_code == 200
            assert len(list_res.json()) == 1

            # Update
            patch_res = await client.patch(
                f"/api/v1/incidents/{incident_id}",
                json={"status": "resolved"},
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["status"] == "resolved"

            # Delete
            del_res = await client.delete(f"/api/v1/incidents/{incident_id}")
            assert del_res.status_code == 204
    finally:
        app.dependency_overrides.clear()
