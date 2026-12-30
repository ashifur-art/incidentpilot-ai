from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from infrastructure.database.session import engine
from presentation.api.v1.routers.auth import router as auth_router
from presentation.api.v1.routers.incidents import router as incidents_router
from presentation.api.v1.routers.triage import router as triage_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title=settings.app_name, version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)



@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    return {"app": settings.app_name, "version": "0.3.0", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "environment": settings.env}


app.include_router(auth_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(triage_router, prefix="/api/v1")

from presentation.api.v1.routers.health import router as health_router
app.include_router(health_router)
