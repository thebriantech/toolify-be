"""
Database factory — creates the right manager + connects using config values.

The ``db_type`` config field determines which backend is used:

    db_type = "postgresql"  → PostgreSQLManager

Usage (in main.py lifespan):
    from app.db.factory import create_db_from_config

    manager = create_db_from_config(cfg)
    register_manager("default", manager)
"""

from __future__ import annotations

from typing import Any

from app.db.base_manager import BaseDatabaseManager


def create_db_from_config(cfg: Any, alias: str = "default") -> BaseDatabaseManager:
    """
    Instantiate and **connect** the database manager that matches
    ``cfg.db_type``.

    Args:
        cfg:   An ``AppConfig`` (or any object with the expected attributes).
        alias: Informational — not used here, but handy for logging.

    Returns:
        A connected ``BaseDatabaseManager`` instance.

    Raises:
        ValueError: if ``cfg.db_type`` is not a recognised backend.
    """
    db_type = cfg.db_type.lower().strip()

    if db_type in ("postgresql", "postgres", "pg"):
        return _create_postgresql(cfg)

    raise ValueError(
        f"Unknown db_type '{cfg.db_type}'.  "
        f"Supported values: postgresql"
    )


# ── Private helpers per backend ────────────────────────────────────────────

def _create_postgresql(cfg: Any) -> BaseDatabaseManager:
    from app.db.postgresql_manager import PostgreSQLManager

    mgr = PostgreSQLManager()
    mgr.connect(
        host=cfg.pg_host,
        port=cfg.pg_port,
        username=cfg.pg_username,
        password=cfg.pg_password,
        database=cfg.pg_database,
        pool_size=cfg.pg_pool_size,
        max_overflow=cfg.pg_max_overflow,
    )
    return mgr