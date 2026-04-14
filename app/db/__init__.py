"""Database layer — async-native backend-agnostic interface.

Public API:

    from app.db import BaseDocument, BaseDatabaseManager
    from app.db import PostgreSQLManager, PostgreSQLDocument
    from app.db import register_manager, get_manager, disconnect_all
"""

from .base_manager import BaseDatabaseManager
from .base_document import BaseDocument
from .registry import register_manager, get_manager, disconnect_all, list_managers
from .factory import create_db_from_config

try:
    from .sql_manager import SQLManager
    from .postgresql_manager import PostgreSQLManager
    from .postgresql_document import PostgreSQLDocument
except Exception:
    SQLManager = None
    PostgreSQLManager = None
    PostgreSQLDocument = None

__all__ = [
    "BaseDatabaseManager", "BaseDocument",
    "SQLManager",
    "PostgreSQLManager", "PostgreSQLDocument",
    "create_db_from_config",
    "register_manager", "get_manager", "disconnect_all", "list_managers",
]