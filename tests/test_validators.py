"""
tests/test_validators.py
------------------------
Tests for utils/validators.py and the CSV helper.
These tests do NOT need MySQL. Run them with:   pytest tests/test_validators.py
"""

import pandas as pd

from utils.helpers import dataframe_to_csv
from utils.validators import (
    calculate_consumption,
    is_valid_email,
    is_valid_phone,
    validate_connection_fields,
    validate_consumer,
    validate_readings,
)


# ---------------------------- phone ----------------------------
def test_valid_phone():
    assert is_valid_phone("9876543210") is True


def test_phone_with_letters_is_invalid():
    assert is_valid_phone("98765abcde") is False


def test_phone_too_short_or_too_long():
    assert is_valid_phone("12345") is False
    assert is_valid_phone("12345678901") is False


def test_empty_phone_is_invalid():
    assert is_valid_phone("") is False
    assert is_valid_phone(None) is False


# ---------------------------- email ----------------------------
def test_email_is_optional():
    assert is_valid_email("") is True
    assert is_valid_email(None) is True


def test_valid_and_invalid_email():
    assert is_valid_email("rahul@gmail.com") is True
    assert is_valid_email("rahul@gmail") is False
    assert is_valid_email("rahul.gmail.com") is False
    assert is_valid_email("@gmail.com") is False


# ------------------------- consumer form -------------------------
def test_valid_consumer_has_no_errors():
    assert validate_consumer("Asha", "9876500000", "", "Lake Road", "Kolkata") == []


def test_missing_mandatory_fields():
    errors = validate_consumer("", "", "", "", "")
    assert len(errors) == 4  # name, phone, address, city


def test_name_with_only_spaces_is_rejected():
    errors = validate_consumer("   ", "9876500000", "", "Road", "City")
    assert "Name is mandatory." in errors


def test_bad_phone_and_email_in_form():
    errors = validate_consumer("Asha", "123", "bad-email", "Road", "City")
    assert len(errors) == 2


# ------------------------- connection form -------------------------
def test_connection_dropdown_values():
    assert validate_connection_fields("DOMESTIC", "ACTIVE") == []
    assert validate_connection_fields("COMMERCIAL", "INACTIVE") == []
    assert len(validate_connection_fields("INDUSTRIAL", "ACTIVE")) == 1
    assert len(validate_connection_fields("DOMESTIC", "PAUSED")) == 1


# --------------------------- meter readings ---------------------------
def test_valid_readings():
    assert validate_readings(1000, 1100) == []
    assert validate_readings(500, 500) == []  # equal is allowed


def test_current_lower_than_previous_is_invalid():
    errors = validate_readings(1100, 1000)
    assert len(errors) == 1


def test_negative_readings_are_invalid():
    assert len(validate_readings(-5, 10)) == 1
    assert len(validate_readings(0, -1)) >= 1


def test_non_numeric_readings():
    assert validate_readings("abc", 10) == ["Meter readings must be numbers."]


def test_non_finite_readings_are_rejected():
    assert validate_readings(float("nan"), 10) == [
        "Meter readings must be finite numbers."
    ]
    assert validate_readings(0, float("inf")) == [
        "Meter readings must be finite numbers."
    ]


def test_consumption_calculation():
    assert calculate_consumption(1000, 1100) == 100
    assert calculate_consumption(2000.5, 2150.75) == 150.25
    assert calculate_consumption(300, 300) == 0


# ------------------------------ CSV export ------------------------------
def test_csv_export_contains_header_and_rows():
    df = pd.DataFrame([{"consumer_id": 1, "name": "Rahul"}])
    csv_text = dataframe_to_csv(df).decode("utf-8-sig")
    assert "consumer_id,name" in csv_text
    assert "1,Rahul" in csv_text
