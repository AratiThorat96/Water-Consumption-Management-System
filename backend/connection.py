"""
backend/connection.py
---------------------
CRUD functions for the `connections` table (water connections).
"""

from datetime import date

from backend.consumer import get_consumer_by_id
from backend.db import DatabaseError
from backend.operations import run_command, run_query, run_query_one
from utils.validators import format_errors, validate_connection_fields

# The SELECT used by several functions (connection + consumer details)
_BASE_SELECT = """
    SELECT
        cn.connection_id,
        cn.consumer_id,
        c.name AS consumer_name,
        c.phone,
        cn.connection_type,
        cn.connection_date,
        cn.status
    FROM connections cn
    INNER JOIN consumers c ON cn.consumer_id = c.consumer_id
"""


# ------------------------------ CREATE ------------------------------
def add_connection(consumer_id, connection_type, connection_date=None, status="ACTIVE"):
    """Add a new water connection for an existing consumer. Returns the new id."""
    errors = validate_connection_fields(connection_type, status)
    if errors:
        raise ValueError(format_errors(errors))

    if get_consumer_by_id(consumer_id) is None:
        raise DatabaseError(f"Consumer with ID {consumer_id} was not found.")

    query = """
        INSERT INTO connections
            (consumer_id, connection_type, connection_date, status)
        VALUES (%s, %s, %s, %s)
    """
    values = (
        int(consumer_id),
        connection_type,
        connection_date or date.today(),
        status,
    )
    return run_command(query, values)


# ------------------------------- READ -------------------------------
def get_all_connections():
    """Return every connection with the consumer's name and phone."""
    return run_query(_BASE_SELECT + " ORDER BY cn.connection_id DESC")


def get_connection_by_id(connection_id):
    """Return one connection (dictionary) or None."""
    return run_query_one(
        _BASE_SELECT + " WHERE cn.connection_id = %s", (int(connection_id),)
    )


def search_connections(keyword):
    """Search by connection ID, consumer name, phone, type or status."""
    keyword = (keyword or "").strip()
    if keyword == "":
        raise ValueError("Please enter something to search.")

    # If the keyword is a number, it can also match the connection ID exactly.
    connection_id = int(keyword) if keyword.isdigit() else -1
    pattern = f"%{keyword}%"

    query = _BASE_SELECT + """
        WHERE cn.connection_id = %s
           OR c.name LIKE %s
           OR c.phone LIKE %s
           OR cn.connection_type LIKE %s
           OR cn.status LIKE %s
        ORDER BY cn.connection_id DESC
    """
    return run_query(query, (connection_id, pattern, pattern, pattern, pattern))


def get_connection_options():
    """Return connections for dropdown lists."""
    return run_query(
        _BASE_SELECT + " ORDER BY cn.connection_id"
    )


# ------------------------------ UPDATE ------------------------------
def update_connection(connection_id, consumer_id, connection_type, connection_date, status):
    """Update the details of a water connection."""
    errors = validate_connection_fields(connection_type, status)
    if errors:
        raise ValueError(format_errors(errors))

    if get_connection_by_id(connection_id) is None:
        raise DatabaseError(f"Connection with ID {connection_id} was not found.")
    if get_consumer_by_id(consumer_id) is None:
        raise DatabaseError(f"Consumer with ID {consumer_id} was not found.")

    query = """
        UPDATE connections
        SET consumer_id = %s,
            connection_type = %s,
            connection_date = %s,
            status = %s
        WHERE connection_id = %s
    """
    values = (
        int(consumer_id),
        connection_type,
        connection_date,
        status,
        int(connection_id),
    )
    run_command(query, values)
    return True


# ------------------------------ DELETE ------------------------------
def count_connection_readings(connection_id):
    """How many meter readings belong to this connection?"""
    row = run_query_one(
        "SELECT COUNT(*) AS total FROM meter_readings WHERE connection_id = %s",
        (int(connection_id),),
    )
    return row["total"]


def delete_connection(connection_id):
    """Delete a connection. Blocked if meter readings exist for it."""
    if get_connection_by_id(connection_id) is None:
        raise DatabaseError(f"Connection with ID {connection_id} was not found.")

    total = count_connection_readings(connection_id)
    if total > 0:
        raise DatabaseError(
            f"This connection cannot be deleted because it has {total} meter "
            "reading(s). Delete those readings first."
        )

    run_command(
        "DELETE FROM connections WHERE connection_id = %s", (int(connection_id),)
    )
    return True
