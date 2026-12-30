from collections.abc import AsyncGenerator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _normalize_async_database_url(raw_url: str) -> tuple[str, dict]:
    url = raw_url.strip()
    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]

    parts = urlsplit(url)
    query_params = dict(parse_qsl(parts.query, keep_blank_values=True))

    ssl_mode = query_params.pop("sslmode", None)
    query_params.pop("channel_binding", None)

    connect_args: dict = {}
    if ssl_mode in {"require", "verify-ca", "verify-full"} or "neon.tech" in parts.netloc or "supabase.co" in parts.netloc:
        connect_args["ssl"] = True

    cleaned_query = urlencode(query_params)
    normalized_url = urlunsplit((parts.scheme, parts.netloc, parts.path, cleaned_query, cleaned_fragment := parts.fragment))
    return normalized_url, connect_args


settings = get_settings()
_db_url, _connect_args = _normalize_async_database_url(settings.database_url)

engine = create_async_engine(
    _db_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
    connect_args=_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
