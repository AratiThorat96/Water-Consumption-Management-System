"""
backend/db.py
-------------
Opens the MySQL connection and turns confusing MySQL errors into
friendly messages that can be shown in the Streamlit application.
"""

import mysql.connector

from config.config import get_db_config


class DatabaseError(Exception):
    """Our own error type. Its text is always safe to show to the user."""


def friendly_message(error):
    """Convert a mysql.connector error into an easy-to-understand message."""
    code = getattr(error, "errno", None)
    text = str(error)

    if code == 1045:
        return ("Access denied: the MySQL username or password is wrong. "
                "Please check DB_USER and DB_PASSWORD in your .env file.")
    if code == 1049:
        return ("Database not found. Please run database/database.sql in "
                "MySQL Workbench to create 'water_db', or check DB_NAME in .env.")
    if code in (2002, 2003, 2005, 2013):
        return ("Cannot connect to MySQL. Make sure MySQL Server is running and "
                "that DB_HOST and DB_PORT in your .env file are correct.")
    if code == 1062:
        if "phone" in text.lower():
            return "This phone number is already registered. Please use a different one."
        return "A record with the same unique value already exists."
    if code == 1451:
        return ("This record cannot be deleted because other records depend on it. "
                "Delete the dependent records first.")
    if code == 1452:
        return ("The selected consumer or connection does not exist, so the "
                "record cannot be saved.")
    if code == 3819:
        return ("A database rule was broken. Check that readings are not negative "
                "and that the current reading is not lower than the previous one.")
    if code == 1048:
        return "A mandatory field was left empty."
    if code in (1146, 1054):
        return ("The database tables are missing or outdated. Please run "
                "database/database.sql again in MySQL Workbench.")
    if code == 1406:
        return "One of the values is too long for its field."

    return f"Database error: {text}"


def get_connection():
    """Open and return a new MySQL connection.

    Raises DatabaseError with a friendly message if the connection fails.
    The caller must close the connection (we always do this in a finally block).
    """
    settings = get_db_config()
    try:
        return mysql.connector.connect(
            host=settings["host"],
            port=settings["port"],
            user=settings["user"],
            password=settings["password"],
            database=settings["database"],
            connection_timeout=5,
        )
    except mysql.connector.Error as error:
        raise DatabaseError(friendly_message(error)) from error


def check_connection():
    """Check whether MySQL can be reached.

    Returns a tuple: (True/False, message)
    """
    try:
        connection = get_connection()
    except DatabaseError as error:
        return False, str(error)

    try:
        if connection.is_connected():
            return True, "MySQL connected successfully."
        return False, "MySQL connection could not be opened."
    finally:
        connection.close()

