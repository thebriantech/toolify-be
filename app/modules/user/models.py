from __future__ import annotations

from app.db.postgresql_document import PostgreSQLDocument

class UserPg(PostgreSQLDocument):
    _table_name = "users"
    _manager_alias = "postgres"
    _DDL = """
        CREATE TABLE IF NOT EXISTS users (
            username        VARCHAR(255) PRIMARY KEY,
            user_group      VARCHAR(255) NOT NULL,
            email           VARCHAR(255) NOT NULL,
            hashed_password TEXT NOT NULL,
            auth_provider TEXT,
            provider_id TEXT,
            avatar_url TEXT
        )
    """

    @classmethod
    def ensure_indexes(cls) -> None:
        pass

def get_user_model():
    """Return the right User model class for the configured DB backend.

    Used by the auth module (login / token verification) where a single
    backend is selected via ``db_type`` in the app config.
    """
    from app.configs import ConfigManager
    db = ConfigManager.config.db_type.lower()
    return {
        "postgresql": UserPg,
        "postgres": UserPg,
        "pg": UserPg,
    }.get(db, UserPg)
