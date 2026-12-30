import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
_raw_db_url = os.getenv("DATABASE_URL")
_connect_args: dict = {}

if _raw_db_url:
    _url = _raw_db_url
    if _url.startswith("postgresql://"):
        _url = _url.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif _url.startswith("postgres://"):
        _url = _url.replace("postgres://", "postgresql+asyncpg://", 1)

    _parts = urlsplit(_url)
    _query = dict(parse_qsl(_parts.query, keep_blank_values=True))
    _sslmode = _query.pop("sslmode", None)
    _query.pop("channel_binding", None)
    if _sslmode in {"require", "verify-ca", "verify-full"}:
        _connect_args["ssl"] = True

    _clean_url = urlunsplit(
        (_parts.scheme, _parts.netloc, _parts.path, urlencode(_query), _parts.fragment)
    )
    config.set_main_option("sqlalchemy.url", str(make_url(_clean_url)))


