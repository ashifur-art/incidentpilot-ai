# IncidentPilot AI


---

## Architecture & Progression (Levels 1-4)

### Level 1 - Core API & Baseline Triage
- FastAPI service structure with structured incident endpoints and rule-based triage fallback (StructuredRuleTriageAdapter).
- Local development setup via .venv, PYTHONPATH=src, and environment configuration in .env.example.

### Level 3 - Authentication, RBAC & Ownership
- JWT/auth guardrails with role-based access control (RBAC) and resource ownership enforcement on incident CRUD and triage routes.
- Verified with unit/integration coverage across CRUD, Auth, and Triage scenarios.

### Level 4 - Production Triage Infrastructure & Migrations
- LangGraph Triage Adapter (src/infrastructure/ai/langgraph_triage_adapter.py): Async structured LLM triage with timeout protection, consecutive-failure circuit breaker, cooldown recovery, and automatic fallback to the rule adapter.
- Settings & DI Factory (src/infrastructure/ai/triage_factory.py): TriageSettings.from_env() and build_triage_service() supporting TRIAGE_PROVIDER, TRIAGE_TIMEOUT_SECONDS, TRIAGE_FAILURE_THRESHOLD, and TRIAGE_COOLDOWN_SECONDS.
- Database Migrations (Neon / PostgreSQL + asyncpg): Async Alembic setup (alembic/env.py) adding incidents.created_by (UUID, nullable, indexed) with URL/SSL sanitization.
- Unit Tests: tests/unit/test_triage_factory.py covering defaults, env normalization, missing LLM client fallback, and LangGraphTriageAdapter wiring.

### Quick Commands
- pytest: PYTHONPATH=src .venv/Scripts/python.exe -m pytest -q
- alembic head: .venv/Scripts/python.exe -m alembic upgrade head
- alembic current: .venv/Scripts/python.exe -m alembic current

