"""
backend/consumer.py
-------------------
CRUD functions for the `consumers` table.

Validation problems raise ValueError.
Database problems raise DatabaseError.
Both contain messages that are safe to show to the user.
"""

from datetime import date

from backend.db import DatabaseError
from backend.operations import run_command, run_query, run_query_one
from utils.validators import format_errors, validate_consumer


def _clean(value):
    """Remove spaces around text. Empty text becomes None."""
    value = (value or "").strip()
    return value if value else None


# ------------------------------ CREATE ------------------------------
def add_consumer(name, phone, email, address, city, registration_date=None):
    """Register a new consumer. Returns the new consumer_id."""
    errors = validate_consumer(name, phone, email, address, city)
    if errors:
        raise ValueError(format_errors(errors))

    query = """
        INSERT INTO consumers
            (name, phone, email, address, city, registration_date)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    values = (
        name.strip(),
        phone.strip(),
        _clean(email),
        address.strip(),
        city.strip(),
        registration_date or date.today(),
    )
    return run_command(query, values)


# ------------------------------- READ -------------------------------
def get_all_consumers():
    """Return all consumers (newest first)."""
    return run_query("SELECT * FROM consumers ORDER BY consumer_id DESC")


def get_consumer_by_id(consumer_id):
    """Return one consumer (dictionary) or None if not found."""
    return run_query_one(
        "SELECT * FROM consumers WHERE consumer_id = %s", (int(consumer_id),)
    )


def search_consumers(keyword):
    """Search consumers by name OR phone number (partial match allowed)."""
    keyword = (keyword or "").strip()
    if keyword == "":
        raise ValueError("Please enter a name or phone number to search.")

    query = """
        SELECT *
        FROM consumers
        WHERE name LIKE %s OR phone LIKE %s
        ORDER BY name
    """
    pattern = f"%{keyword}%"
    return run_query(query, (pattern, pattern))


def get_consumer_options():
    """Return (consumer_id, name) for dropdown lists."""
    return run_query(
        "SELECT consumer_id, name, phone FROM consumers ORDER BY name"
    )


# ------------------------------ UPDATE ------------------------------
def update_consumer(consumer_id, name, phone, email, address, city):
    """Update all editable details of a consumer."""
    errors = validate_consumer(name, phone, email, address, city)
    if errors:
        raise ValueError(format_errors(errors))

    if get_consumer_by_id(consumer_id) is None:
        raise DatabaseError(f"Consumer with ID {consumer_id} was not found.")

    query = """
        UPDATE consumers
        SET name = %s,
            phone = %s,
            email = %s,
            address = %s,
            city = %s
        WHERE consumer_id = %s
    """
    values = (
        name.strip(),
        phone.strip(),
        _clean(email),
        address.strip(),
        city.strip(),
        int(consumer_id),
    )
    run_command(query, values)
    return True


# ------------------------------ DELETE ------------------------------
def count_consumer_connections(consumer_id):
    """How many connections does this consumer own?"""
    row = run_query_one(
        "SELECT COUNT(*) AS total FROM connections WHERE consumer_id = %s",
        (int(consumer_id),),
    )
    return row["total"]


def delete_consumer(consumer_id):
    """Delete a consumer. Blocked if the consumer still has connections."""
    if get_consumer_by_id(consumer_id) is None:
        raise DatabaseError(f"Consumer with ID {consumer_id} was not found.")

    total = count_consumer_connections(consumer_id)
    if total > 0:
        raise DatabaseError(
            f"This consumer cannot be deleted because they still have {total} "
            "water connection(s). Delete those connections first."
        )

    run_command("DELETE FROM consumers WHERE consumer_id = %s", (int(consumer_id),))
    return True
