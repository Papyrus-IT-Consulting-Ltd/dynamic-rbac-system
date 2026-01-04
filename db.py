from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text, inspect
from config import Config

db = SQLAlchemy()

def get_table_columns(table_name):
    """Get column information for a table from information_schema"""
    engine = db.engine
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY, COLUMN_DEFAULT
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = :schema AND TABLE_NAME = :table
            ORDER BY ORDINAL_POSITION
        """), {"schema": Config.DB_NAME, "table": table_name})
        return [dict(row._mapping) for row in result]

def get_all_tables():
    """Get all tables in the current schema"""
    engine = db.engine
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT TABLE_NAME
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = :schema
            AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """), {"schema": Config.DB_NAME})
        return [row[0] for row in result]

def get_table_primary_key(table_name):
    """Get the primary key column name for a table"""
    engine = db.engine
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT COLUMN_NAME
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = :schema
            AND TABLE_NAME = :table
            AND CONSTRAINT_NAME = 'PRIMARY'
            LIMIT 1
        """), {"schema": Config.DB_NAME, "table": table_name})
        row = result.fetchone()
        return row[0] if row else None

def get_table_row(table_name, pk_column, pk_value):
    """Get a single row by primary key"""
    engine = db.engine
    with engine.connect() as conn:
        result = conn.execute(
            text(f"SELECT * FROM `{table_name}` WHERE `{pk_column}` = :pk"),
            {"pk": pk_value}
        )
        row = result.fetchone()
        return dict(row._mapping) if row else None

def get_table_rows(table_name, limit=50, offset=0):
    """Get paginated rows from a table"""
    engine = db.engine
    with engine.connect() as conn:
        result = conn.execute(
            text(f"SELECT * FROM `{table_name}` LIMIT :limit OFFSET :offset"),
            {"limit": limit, "offset": offset}
        )
        return [dict(row._mapping) for row in result]

def count_table_rows(table_name):
    """Count total rows in a table"""
    engine = db.engine
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) as count FROM `{table_name}`"))
        return result.fetchone()[0]

def insert_table_row(table_name, data):
    """Insert a new row into a table"""
    engine = db.engine
    columns = ', '.join([f"`{k}`" for k in data.keys()])
    placeholders = ', '.join([f":{k}" for k in data.keys()])
    
    with engine.connect() as conn:
        result = conn.execute(
            text(f"INSERT INTO `{table_name}` ({columns}) VALUES ({placeholders})"),
            data
        )
        conn.commit()
        return result.lastrowid

def update_table_row(table_name, pk_column, pk_value, data):
    """Update a row in a table"""
    engine = db.engine
    set_clause = ', '.join([f"`{k}` = :{k}" for k in data.keys()])
    
    with engine.connect() as conn:
        conn.execute(
            text(f"UPDATE `{table_name}` SET {set_clause} WHERE `{pk_column}` = :pk"),
            {**data, "pk": pk_value}
        )
        conn.commit()

def delete_table_row(table_name, pk_column, pk_value):
    """Delete a row from a table"""
    engine = db.engine
    with engine.connect() as conn:
        conn.execute(
            text(f"DELETE FROM `{table_name}` WHERE `{pk_column}` = :pk"),
            {"pk": pk_value}
        )
        conn.commit()

