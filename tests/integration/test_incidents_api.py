from uuid import uuid4

import httpx
import pytest

from app.main import app
from application.use_cases.incident_use_cases import IncidentUseCases
from domain.entities.incident import Incident
from domain.entities.user import User
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.enums.user_enums import UserRole
from domain.exceptions.incident_exceptions import IncidentNotFoundError
from presentation.api.v1.dependencies.auth import get_current_user
from presentation.api.v1.routers.incidents import get_incident_use_cases


class FakeIncidentRepository:
    def __init__(self) -> None:
        self.items = {}

    async def create(self, incident: Incident) -> Incident:
        self.items[incident.id] = incident
        return incident

    async def list(self, severity=None, status=None):
        return list(self.items.values())

    async def get_by_id(self, incident_id):
        return self.items.get(incident_id)

    async def update(self, incident: Incident) -> Incident:
        self.items[incident.id] = incident
        return incident

    async def delete(self, incident_id) -> None:
        self.items.pop(incident_id, None)


@pytest.mark.asyncio
async def test_incident_crud_flow():
    fake_repo = FakeIncidentRepository()
    actor = User(
        id=uuid4(),
        email="ops@test.com",
        full_name="Ops",
        hashed_password="hashed-password",
        role=UserRole.ADMIN,
    )

    app.dependency_overrides[get_incident_use_cases] = lambda: IncidentUseCases(fake_repo)
    app.dependency_overrides[get_current_user] = lambda: actor
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            create_res = await client.post(
                "/api/v1/incidents",
                json={
                    "title": "502 Bad Gateway",
                    "service": "payment-api",
                    "environment": "production",
                    "severity": IncidentSeverity.CRITICAL.value,
                    "error_log": "Database connection timeout.",
                },
            )
            assert create_res.status_code == 201
            created = create_res.json()
            inc_id = created["id"]

            list_res = await client.get("/api/v1/incidents")
            assert list_res.status_code == 200
            assert len(list_res.json()) == 1

            patch_res = await client.patch(
                f"/api/v1/incidents/{inc_id}",
                json={"status": IncidentStatus.INVESTIGATING.value},
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["status"] == "investigating"

            del_res = await client.delete(f"/api/v1/incidents/{inc_id}")
            assert del_res.status_code == 204
    finally:
        app.dependency_overrides.clear()
