from app.db.postgresql_document import PostgreSQLDocument

class TaskPg(PostgreSQLDocument):
    _table_name = "tasks"
    _manager_alias = "postgres"
    _DDL = """
        CREATE TABLE IF NOT EXISTS tasks (
            task_id     VARCHAR(64) PRIMARY KEY,
            title       VARCHAR(255) NOT NULL,
            description TEXT,
            status      VARCHAR(32) NOT NULL DEFAULT 'todo',
            assignee    VARCHAR(255) NOT NULL
        )
    """

    @classmethod
    def ensure_indexes(cls) -> None:
        pass