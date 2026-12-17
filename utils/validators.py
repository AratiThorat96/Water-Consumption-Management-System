"""
utils/validators.py
-------------------
Simple validation functions used by the backend (and tested in tests/).

Every function here is plain Python. None of them touch the database.
"""

import math
import re

# Allowed values (must match the database CHECK constraints)
CONNECTION_TYPES = ["DOMESTIC", "COMMERCIAL"]
CONNECTION_STATUSES = ["ACTIVE", "INACTIVE"]

# Largest number that fits in DECIMAL(10,2)
MAX_READING_VALUE = 99999999.99

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


# ----------------------------------------------------------
# Single-field checks (return True / False)
# ----------------------------------------------------------
def is_valid_phone(phone):
    """Phone must contain exactly 10 digits (0-9) and nothing else."""
    phone = str(phone or "").strip()
    return phone.isascii() and phone.isdigit() and len(phone) == 10


def is_valid_email(email):
    """Email is optional. An empty email is valid; otherwise check the format."""
    email = str(email or "").strip()
    if email == "":
        return True
    return bool(EMAIL_PATTERN.match(email))


def is_not_empty(value):
    """True when the value has at least one visible character."""
    return str(value or "").strip() != ""


# ----------------------------------------------------------
# Whole-form checks (return a list of error messages)
# An empty list means "everything is valid".
# ----------------------------------------------------------
def validate_consumer(name, phone, email, address, city):
    """Validate the consumer form. Returns a list of error messages."""
    errors = []

    if not is_not_empty(name):
        errors.append("Name is mandatory.")
    elif len(name.strip()) > 100:
        errors.append("Name must not be longer than 100 characters.")

    if not is_not_empty(phone):
        errors.append("Phone number is mandatory.")
    elif not is_valid_phone(phone):
        errors.append("Phone number must contain exactly 10 digits.")

    if not is_valid_email(email):
        errors.append("Email format is invalid (example: name@example.com).")
    elif len(str(email or "").strip()) > 100:
        errors.append("Email must not be longer than 100 characters.")

    if not is_not_empty(address):
        errors.append("Address is mandatory.")
    elif len(address.strip()) > 200:
        errors.append("Address must not be longer than 200 characters.")

    if not is_not_empty(city):
        errors.append("City is mandatory.")
    elif len(city.strip()) > 50:
        errors.append("City must not be longer than 50 characters.")

    return errors


def validate_connection_fields(connection_type, status):
    """Validate the dropdown values of a water connection."""
    errors = []
    if connection_type not in CONNECTION_TYPES:
        errors.append("Connection type must be DOMESTIC or COMMERCIAL.")
    if status not in CONNECTION_STATUSES:
        errors.append("Status must be ACTIVE or INACTIVE.")
    return errors


def validate_readings(previous_reading, current_reading):
    """Validate the two meter readings. Returns a list of error messages."""
    errors = []

    try:
        previous_reading = float(previous_reading)
        current_reading = float(current_reading)
    except (TypeError, ValueError):
        return ["Meter readings must be numbers."]

    if not math.isfinite(previous_reading) or not math.isfinite(current_reading):
        return ["Meter readings must be finite numbers."]

    if previous_reading < 0:
        errors.append("Previous reading cannot be negative.")
    if current_reading < 0:
        errors.append("Current reading cannot be negative.")
    if previous_reading > MAX_READING_VALUE or current_reading > MAX_READING_VALUE:
        errors.append("Meter readings cannot be larger than 99,999,999.99.")
    if current_reading < previous_reading:
        errors.append(
            "Current reading must be greater than or equal to the previous reading."
        )
    return errors


def calculate_consumption(previous_reading, current_reading):
    """Consumption = Current Reading - Previous Reading.

    (The database calculates the same value automatically for stored rows.
    This function is used to preview the value and in the tests.)
    """
    return round(float(current_reading) - float(previous_reading), 2)


def format_errors(errors):
    """Turn a list of messages into one text block for st.error()."""
    if len(errors) == 1:
        return errors[0]
    return "\n".join(f"- {message}" for message in errors)
