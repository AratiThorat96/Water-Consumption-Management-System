"""
backend/meter_reading.py
------------------------
CRUD functions for the `meter_readings` table.

The `consumption` column is calculated by MySQL (generated column):
    consumption = current_reading - previous_reading
so we never insert or update it from Python.
"""

from datetime import date

from backend.connection import get_connection_by_id
from backend.db import DatabaseError
from backend.operations import run_command, run_query, run_query_one
from utils.validators import format_errors, validate_readings

_BASE_SELECT = """
    SELECT
        mr.reading_id,
        mr.connection_id,
        c.name AS consumer_name,
        cn.connection_type,
        mr.previous_reading,
        mr.current_reading,
        mr.consumption,
        mr.reading_date
    FROM meter_readings mr
    INNER JOIN connections cn ON mr.connection_id = cn.connection_id
    INNER JOIN consumers c ON cn.consumer_id = c.consumer_id
"""


def _check_readings(previous_reading, current_reading):
    errors = validate_readings(previous_reading, current_reading)
    if errors:
        raise ValueError(format_errors(errors))


# ------------------------------ CREATE ------------------------------
def add_reading(connection_id, previous_reading, current_reading, reading_date=None):
    """Save a monthly meter reading. Returns the new reading_id."""
    _check_readings(previous_reading, current_reading)

    if get_connection_by_id(connection_id) is None:
        raise DatabaseError(f"Connection with ID {connection_id} was not found.")

    query = """
        INSERT INTO meter_readings
            (connection_id, previous_reading, current_reading, reading_date)
        VALUES (%s, %s, %s, %s)
    """
    values = (
        int(connection_id),
        round(float(previous_reading), 2),
        round(float(current_reading), 2),
        reading_date or date.today(),
    )
    return run_command(query, values)


# ------------------------------- READ -------------------------------
def get_all_readings():
    """Return every meter reading with consumer details (newest first)."""
    return run_query(_BASE_SELECT + " ORDER BY mr.reading_id DESC")


def get_reading_by_id(reading_id):
    """Return one reading (dictionary) or None."""
    return run_query_one(
        _BASE_SELECT + " WHERE mr.reading_id = %s", (int(reading_id),)
    )


def get_recent_readings(limit=10):
    """Return the most recent readings (used on the dashboard)."""
    return run_query(
        _BASE_SELECT + " ORDER BY mr.reading_date DESC, mr.reading_id DESC LIMIT %s",
        (int(limit),),
    )


def get_last_reading_value(connection_id):
    """Return the latest 'current_reading' of a connection (0 if none).

    It is used to pre-fill 'Previous Reading' when adding a new reading.
    """
    row = run_query_one(
        """
        SELECT current_reading
        FROM meter_readings
        WHERE connection_id = %s
        ORDER BY reading_date DESC, reading_id DESC
        LIMIT 1
        """,
        (int(connection_id),),
    )
    return row["current_reading"] if row else 0.0


# ------------------------------ UPDATE ------------------------------
def update_reading(reading_id, connection_id, previous_reading, current_reading, reading_date):
    """Update an existing reading (consumption is recalculated by MySQL)."""
    _check_readings(previous_reading, current_reading)

    if get_reading_by_id(reading_id) is None:
        raise DatabaseError(f"Reading with ID {reading_id} was not found.")
    if get_connection_by_id(connection_id) is None:
        raise DatabaseError(f"Connection with ID {connection_id} was not found.")

    query = """
        UPDATE meter_readings
        SET connection_id = %s,
            previous_reading = %s,
            current_reading = %s,
            reading_date = %s
        WHERE reading_id = %s
    """
    values = (
        int(connection_id),
        round(float(previous_reading), 2),
        round(float(current_reading), 2),
        reading_date,
        int(reading_id),
    )
    run_command(query, values)
    return True


# ------------------------------ DELETE ------------------------------
def delete_reading(reading_id):
    """Delete a meter reading."""
    if get_reading_by_id(reading_id) is None:
        raise DatabaseError(f"Reading with ID {reading_id} was not found.")

    run_command(
        "DELETE FROM meter_readings WHERE reading_id = %s", (int(reading_id),)
    )
    return True
