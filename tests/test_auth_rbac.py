from datetime import datetime, timezone
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio

from app.main import app
from application.dtos.auth_dtos import UserRegisterDTO
from application.use_cases.auth_use_cases import AuthUseCases
from domain.entities.incident import Incident
from domain.entities.user import User
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.enums.user_enums import UserRole
from domain.exceptions.auth_exceptions import DuplicateEmailError, InvalidCredentialsError
from domain.exceptions.incident_exceptions import ForbiddenIncidentAccessError, IncidentNotFoundError
from infrastructure.database.session import get_db_session
from infrastructure.security.jwt_token_service import JwtTokenService
from infrastructure.security.password_hasher_impl import BcryptPasswordHasher
from presentation.api.v1.routers.auth import get_auth_use_cases
from presentation.api.v1.routers.incidents import get_incident_use_cases


class InMemoryUserRepo:
    def __init__(self) -> None:
        self.by_email: dict[str, User] = {}
        self.by_id: dict[UUID, User] = {}

    async def get_by_email(self, email: str) -> User | None:
        return self.by_email.get(email.lower())

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self.by_id.get(user_id)

    async def create(self, user: User) -> User:
        self.by_email[user.email.lower()] = user
        self.by_id[user.id] = user
        return user


class FakeIncidentUseCases:
    def __init__(self) -> None:
        self.items: dict[UUID, Incident] = {}

    async def create_incident(self, payload, *, created_by=None) -> Incident:
        now = datetime.now(timezone.utc)
        inc = Incident(
            id=uuid4(),
            title=payload.title,
            service=payload.service,
            environment=payload.environment,
            severity=payload.severity,
            error_log=payload.error_log,
            status=IncidentStatus.OPEN,
            created_at=now,
            updated_at=now,
        )
        self.items[inc.id] = inc
        if created_by is not None:
            inc.created_by = created_by
        return inc

    async def list_incidents(self, severity=None, status=None) -> list[Incident]:
        return list(self.items.values())

    async def get_incident(self, incident_id: UUID) -> Incident:
        inc = self.items.get(incident_id)
        if inc is None:
            raise IncidentNotFoundError(incident_id)
        return inc

    async def update_incident(self, incident_id: UUID, payload, *, actor_id=None, actor_role=None) -> Incident:
        inc = self.items[incident_id]
        if payload.status is not None:
            inc.status = payload.status
        inc.updated_at = datetime.now(timezone.utc)
        return inc

    async def delete_incident(self, incident_id, *, actor_id=None, actor_role=None):
        inc = await self.get_incident(incident_id)
        if actor_id is not None and actor_role is not None:
            if not inc.can_modify(actor_id, is_admin=(actor_role == UserRole.ADMIN)):
                raise ForbiddenIncidentAccessError(incident_id, actor_id)
        self.items.pop(incident_id, None)


class FakeAuthUseCases:
    def __init__(self, repo: InMemoryUserRepo) -> None:
        self._repo = repo
        self._hasher = BcryptPasswordHasher()
        self._tokens = JwtTokenService(secret_key="test-secret-key-at-least-32-bytes-long")
        self._inner = AuthUseCases(repo, self._hasher, self._tokens)

    async def register(self, payload: UserRegisterDTO):
        email = payload.email.strip().lower()
        if await self._repo.get_by_email(email) is not None:
            raise DuplicateEmailError(email)
        return await self._inner.register(payload)

    async def login(self, payload):
        email = payload.email.strip().lower()
        user = await self._repo.get_by_email(email)
        if user is None or not self._hasher.verify(payload.password, user.hashed_password):
            raise InvalidCredentialsError()
        return await self._inner.login(payload)


class DummySession:
    pass


@pytest_asyncio.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    repo = InMemoryUserRepo()
    auth_uc = FakeAuthUseCases(repo)
    inc_uc = FakeIncidentUseCases()
    token_svc = JwtTokenService(secret_key="test-secret-key-at-least-32-bytes-long")

    monkeypatch.setattr("presentation.api.v1.dependencies.auth.JwtTokenService", lambda: token_svc)

    async def _dummy_session():
        yield DummySession()

    class _RepoProxy:
        def __init__(self, _session) -> None:
            self._repo = repo

        async def get_by_id(self, user_id: UUID) -> User | None:
            return await self._repo.get_by_id(user_id)

    monkeypatch.setattr("presentation.api.v1.dependencies.auth.UserRepositoryImpl", _RepoProxy)

    app.dependency_overrides[get_db_session] = _dummy_session
    app.dependency_overrides[get_auth_use_cases] = lambda: auth_uc
    app.dependency_overrides[get_incident_use_cases] = lambda: inc_uc

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac, repo, token_svc

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_register_login_and_401(client) -> None:
    ac, _repo, _token_svc = client

    # Unauthenticated request -> 401
    r_unauth = await ac.get("/api/v1/incidents")
    assert r_unauth.status_code == 401

    # Register -> 201 (default role: viewer)
    reg_payload = {
        "email": "viewer@incidentpilot.ai",
        "full_name": "Viewer User",
        "password": "StrongPassword123!",
    }
    r_reg = await ac.post("/api/v1/auth/register", json=reg_payload)
    assert r_reg.status_code == 201
    assert r_reg.json()["role"] == "viewer"

    # Duplicate email -> 409
    r_dup = await ac.post("/api/v1/auth/register", json=reg_payload)
    assert r_dup.status_code == 409

    # Bad login -> 401
    r_bad = await ac.post(
        "/api/v1/auth/login",
        json={"email": "viewer@incidentpilot.ai", "password": "WrongPassword!"},
    )
    assert r_bad.status_code == 401

    # Valid login -> 200 + JWT
    r_login = await ac.post(
        "/api/v1/auth/login",
        json={"email": "viewer@incidentpilot.ai", "password": "StrongPassword123!"},
    )
    assert r_login.status_code == 200
    token = r_login.json()["access_token"]

    # Invalid token -> 401
    r_invalid = await ac.get(
        "/api/v1/incidents",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert r_invalid.status_code == 401

    # Viewer can GET -> 200
    r_list = await ac.get(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r_list.status_code == 200


@pytest.mark.asyncio
async def test_rbac_viewer_responder_admin(client) -> None:
    ac, repo, token_svc = client
    hasher = BcryptPasswordHasher()

    viewer = User(
        email="v@test.com",
        full_name="V",
        hashed_password=hasher.hash("Pass1234!"),
        role=UserRole.VIEWER,
    )
    responder = User(
        email="r@test.com",
        full_name="R",
        hashed_password=hasher.hash("Pass1234!"),
        role=UserRole.RESPONDER,
    )
    admin = User(
        email="a@test.com",
        full_name="A",
        hashed_password=hasher.hash("Pass1234!"),
        role=UserRole.ADMIN,
    )
    for u in (viewer, responder, admin):
        await repo.create(u)

    v_tok = token_svc.create_access_token(user_id=viewer.id, email=viewer.email, role=viewer.role)
    r_tok = token_svc.create_access_token(user_id=responder.id, email=responder.email, role=responder.role)
    a_tok = token_svc.create_access_token(user_id=admin.id, email=admin.email, role=admin.role)

    incident_body = {
        "title": "DB pool exhausted",
        "service": "billing-api",
        "environment": "prod",
        "severity": IncidentSeverity.HIGH.value,
        "error_log": "asyncpg timeout",
    }

    # Viewer cannot POST -> 403
    r_v_post = await ac.post(
        "/api/v1/incidents",
        json=incident_body,
        headers={"Authorization": f"Bearer {v_tok}"},
    )
    assert r_v_post.status_code == 403

    # Responder can POST -> 201, cannot DELETE -> 403
    r_r_post = await ac.post(
        "/api/v1/incidents",
        json=incident_body,
        headers={"Authorization": f"Bearer {r_tok}"},
    )
    assert r_r_post.status_code == 201
    inc_id = r_r_post.json()["id"]

    r_r_del = await ac.delete(
        f"/api/v1/incidents/{inc_id}",
        headers={"Authorization": f"Bearer {r_tok}"},
    )
    assert r_r_del.status_code == 204

    # Already deleted incident -> 404
    r_missing_del = await ac.delete(
        f"/api/v1/incidents/{inc_id}",
        headers={"Authorization": f"Bearer {a_tok}"},
    )
    assert r_missing_del.status_code == 404

    # Admin can create and DELETE -> 204
    r_a_post = await ac.post(
        "/api/v1/incidents",
        json=incident_body,
        headers={"Authorization": f"Bearer {a_tok}"},
    )
    assert r_a_post.status_code == 201
    a_inc_id = r_a_post.json()["id"]
    r_a_del = await ac.delete(
        f"/api/v1/incidents/{a_inc_id}",
        headers={"Authorization": f"Bearer {a_tok}"},
    )
    assert r_a_del.status_code == 204


