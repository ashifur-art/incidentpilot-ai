from datetime import datetime, timezone
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio

from app.main import app
from application.use_cases.incident_triage_use_cases import IncidentTriageUseCases
from domain.entities.incident import Incident
from domain.entities.user import User
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.enums.user_enums import UserRole
from domain.exceptions.incident_exceptions import (
    ForbiddenIncidentAccessError,
    IncidentNotFoundError,
)
from infrastructure.ai.structured_triage_adapter import StructuredRuleTriageAdapter
from infrastructure.database.session import get_db_session
from infrastructure.security.jwt_token_service import JwtTokenService
from infrastructure.security.password_hasher_impl import BcryptPasswordHasher
from presentation.api.v1.routers.incidents import get_incident_use_cases
from presentation.api.v1.routers.triage import get_incident_triage_use_cases


class InMemoryUserRepo:
    def __init__(self) -> None:
        self.by_id: dict[UUID, User] = {}

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self.by_id.get(user_id)


class InMemoryIncidentRepo:
    def __init__(self) -> None:
        self.items: dict[UUID, Incident] = {}

    async def create(self, incident: Incident) -> Incident:
        self.items[incident.id] = incident
        return incident

    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        return self.items.get(incident_id)

    async def list(self, severity=None, status=None) -> list[Incident]:
        return list(self.items.values())

    async def update(self, incident: Incident) -> Incident:
        self.items[incident.id] = incident
        return incident

    async def delete(self, incident_id: UUID) -> None:
        self.items.pop(incident_id, None)


class FakeIncidentUseCases:
    def __init__(self, repo: InMemoryIncidentRepo) -> None:
        self._repo = repo

    async def create_incident(self, payload, *, created_by: UUID) -> Incident:
        now = datetime.now(timezone.utc)
        inc = Incident(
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
        return await self._repo.create(inc)

    async def list_incidents(self, severity=None, status=None) -> list[Incident]:
        return await self._repo.list(severity=severity, status=status)

    async def get_incident(self, incident_id: UUID) -> Incident:
        inc = await self._repo.get_by_id(incident_id)
        if inc is None:
            raise IncidentNotFoundError(incident_id)
        return inc

    async def update_incident(self, incident_id: UUID, payload, *, actor_id: UUID, actor_role: UserRole) -> Incident:
        inc = await self.get_incident(incident_id)
        if not inc.can_modify(actor_id, is_admin=(actor_role == UserRole.ADMIN)):
            raise ForbiddenIncidentAccessError(incident_id, actor_id)
        if payload.status is not None:
            inc.status = payload.status
        inc.updated_at = datetime.now(timezone.utc)
        return await self._repo.update(inc)

    async def delete_incident(self, incident_id: UUID, *, actor_id: UUID, actor_role: UserRole) -> None:
        inc = await self.get_incident(incident_id)
        if not inc.can_modify(actor_id, is_admin=(actor_role == UserRole.ADMIN)):
            raise ForbiddenIncidentAccessError(incident_id, actor_id)
        await self._repo.delete(incident_id)


class DummySession:
    pass


@pytest_asyncio.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    user_repo = InMemoryUserRepo()
    inc_repo = InMemoryIncidentRepo()
    inc_uc = FakeIncidentUseCases(inc_repo)
    triage_uc = IncidentTriageUseCases(repo=inc_repo, triage_service=StructuredRuleTriageAdapter())
    token_svc = JwtTokenService(secret_key="test-secret-key-at-least-32-bytes-long")

    monkeypatch.setattr("presentation.api.v1.dependencies.auth.JwtTokenService", lambda: token_svc)

    async def _dummy_session():
        yield DummySession()

    class _UserRepoProxy:
        def __init__(self, _session) -> None:
            pass

        async def get_by_id(self, user_id: UUID) -> User | None:
            return await user_repo.get_by_id(user_id)

    monkeypatch.setattr("presentation.api.v1.dependencies.auth.UserRepositoryImpl", _UserRepoProxy)

    app.dependency_overrides[get_db_session] = _dummy_session
    app.dependency_overrides[get_incident_use_cases] = lambda: inc_uc
    app.dependency_overrides[get_incident_triage_use_cases] = lambda: triage_uc

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac, user_repo, token_svc

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_ownership_and_ai_triage(client) -> None:
    ac, user_repo, token_svc = client
    hasher = BcryptPasswordHasher()

    r1 = User(email="r1@test.com", full_name="R1", hashed_password=hasher.hash("Pass1234!"), role=UserRole.RESPONDER)
    r2 = User(email="r2@test.com", full_name="R2", hashed_password=hasher.hash("Pass1234!"), role=UserRole.RESPONDER)
    admin = User(email="admin@test.com", full_name="Admin", hashed_password=hasher.hash("Pass1234!"), role=UserRole.ADMIN)
    for u in (r1, r2, admin):
        user_repo.by_id[u.id] = u

    t_r1 = token_svc.create_access_token(user_id=r1.id, email=r1.email, role=r1.role)
    t_r2 = token_svc.create_access_token(user_id=r2.id, email=r2.email, role=r2.role)
    t_admin = token_svc.create_access_token(user_id=admin.id, email=admin.email, role=admin.role)

    r_create = await ac.post(
        "/api/v1/incidents",
        json={
            "title": "Database deadlock detected",
            "service": "payment-api",
            "environment": "prod",
            "severity": IncidentSeverity.HIGH.value,
            "error_log": "ERROR: deadlock detected while updating orders",
        },
        headers={"Authorization": f"Bearer {t_r1}"},
    )
    assert r_create.status_code == 201
    inc = r_create.json()
    inc_id = inc["id"]
    assert inc["created_by"] == str(r1.id)

    assert (await ac.patch(f"/api/v1/incidents/{inc_id}", json={"status": "investigating"}, headers={"Authorization": f"Bearer {t_r2}"})).status_code == 403
    assert (await ac.delete(f"/api/v1/incidents/{inc_id}", headers={"Authorization": f"Bearer {t_r2}"})).status_code == 403

    r_triage = await ac.post(
        f"/api/v1/incidents/{inc_id}/triage",
        headers={"Authorization": f"Bearer {t_r1}"},
    )
    assert r_triage.status_code == 200
    triage_data = r_triage.json()
    assert triage_data["suggested_severity"] == "critical"
    assert len(triage_data["next_steps"]) >= 1

    assert (await ac.delete(f"/api/v1/incidents/{inc_id}", headers={"Authorization": f"Bearer {t_admin}"})).status_code == 204
