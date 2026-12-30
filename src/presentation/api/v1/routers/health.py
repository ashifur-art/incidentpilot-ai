from fastapi import APIRouter, Response, status

router = APIRouter(tags=["health"])


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def health_ready(response: Response) -> dict[str, str]:
    try:
        from infrastructure.database import session as db_session
        session_factory = getattr(db_session, "AsyncSessionLocal", None)
        if session_factory is not None:
            from sqlalchemy import text
            async with session_factory() as session:
                await session.execute(text("SELECT 1"))
            return {"status": "ready", "db": "up"}
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "db": "down"}
    return {"status": "ready"}
