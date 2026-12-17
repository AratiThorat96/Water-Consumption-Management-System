"""
backend/operations.py
---------------------
Two small, reusable functions that run SQL safely:

    run_query()    -> for SELECT   (returns rows)
    run_command()  -> for INSERT / UPDATE / DELETE (commit or rollback)

All other backend files (consumer.py, connection.py, ...) use these two.
Every query is PARAMETERISED (%s), which protects against SQL injection.
"""

from decimal import Decimal

import mysql.connector

from backend.db import DatabaseError, friendly_message, get_connection


def _clean_row(row):
    """MySQL returns DECIMAL values as Decimal. Convert them to float
    so Pandas, charts and Streamlit can use them easily."""
    return {
        key: float(value) if isinstance(value, Decimal) else value
        for key, value in row.items()
    }


def run_query(query, params=None):
    """Run a SELECT query and return a list of dictionaries (one per row)."""
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params)
        return [_clean_row(row) for row in cursor.fetchall()]
    except mysql.connector.Error as error:
        raise DatabaseError(friendly_message(error)) from error
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def run_query_one(query, params=None):
    """Run a SELECT query and return only the first row (or None)."""
    rows = run_query(query, params)
    return rows[0] if rows else None


def run_command(query, params=None):
    """Run an INSERT / UPDATE / DELETE inside a transaction.

    - On success the transaction is committed.
    - On any error the transaction is rolled back.

    Returns the new AUTO_INCREMENT id (useful after INSERT).
    """
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(query, params)
        connection.commit()
        return cursor.lastrowid
    except mysql.connector.Error as error:
        connection.rollback()
        raise DatabaseError(friendly_message(error)) from error
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()
