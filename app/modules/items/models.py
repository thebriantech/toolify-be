from app.db.postgresql_document import PostgreSQLDocument

class ItemPg(PostgreSQLDocument):
    _table_name = "items"
    _manager_alias = "postgres"
    _DDL = """
        CREATE TABLE IF NOT EXISTS items (
            item_id     VARCHAR(64) PRIMARY KEY,
            name        VARCHAR(255) NOT NULL,
            description TEXT,
            price       DOUBLE PRECISION NOT NULL DEFAULT 0,
            quantity    INTEGER NOT NULL DEFAULT 0
        )
    """

    @classmethod
    def ensure_indexes(cls) -> None:
        pass
