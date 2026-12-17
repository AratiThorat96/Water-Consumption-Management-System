"""
tests/test_backend.py
---------------------
Tests that use the REAL MySQL database (water_db).

They create their own test records (with phone numbers starting 1000...)
and delete everything again at the end, so your sample data is not harmed.
If MySQL is not running, these tests are skipped automatically.

Run with:   pytest -v
"""

import pytest

from backend.connection import (
    add_connection,
    delete_connection,
    get_all_connections,
    get_connection_by_id,
    search_connections,
    update_connection,
)
from backend.consumer import (
    add_consumer,
    delete_consumer,
    get_all_consumers,
    get_consumer_by_id,
    search_consumers,
    update_consumer,
)
from backend.db import DatabaseError, check_connection
from backend.meter_reading import (
    add_reading,
    delete_reading,
    get_all_readings,
    get_last_reading_value,
    get_reading_by_id,
    update_reading,
)
from backend.operations import run_command
from backend.reports import (
    get_all_consumers_report,
    get_consumer_connection_report,
    get_consumerwise_consumption,
    get_consumption_summary,
    get_dashboard_stats,
)
from utils.helpers import dataframe_to_csv, records_to_dataframe

DB_OK, DB_MESSAGE = check_connection()
pytestmark = pytest.mark.skipif(not DB_OK, reason=f"MySQL not available: {DB_MESSAGE}")

TEST_PHONE = "1000000001"
TEST_PHONE_2 = "1000000002"


def _delete_test_data():
    """Remove all rows created by these tests (child tables first)."""
    run_command(
        """DELETE mr FROM meter_readings mr
           JOIN connections cn ON mr.connection_id = cn.connection_id
           JOIN consumers c ON cn.consumer_id = c.consumer_id
           WHERE c.phone LIKE '1000%'"""
    )
    run_command(
        """DELETE cn FROM connections cn
           JOIN consumers c ON cn.consumer_id = c.consumer_id
           WHERE c.phone LIKE '1000%'"""
    )
    run_command("DELETE FROM consumers WHERE phone LIKE '1000%'")


@pytest.fixture(autouse=True)
def clean_database():
    _delete_test_data()
    yield
    _delete_test_data()


@pytest.fixture
def consumer_id():
    return add_consumer("Test User", TEST_PHONE, "test@example.com", "Test Road", "Testville")


@pytest.fixture
def connection_id(consumer_id):
    return add_connection(consumer_id, "DOMESTIC")


# ----------------------------- connectivity -----------------------------
def test_database_connectivity():
    ok, message = check_connection()
    assert ok is True
    assert "successfully" in message


# ------------------------------- consumers -------------------------------
def test_consumer_registration(consumer_id):
    assert consumer_id > 0
    record = get_consumer_by_id(consumer_id)
    assert record["name"] == "Test User"
    assert record["phone"] == TEST_PHONE


def test_consumer_retrieval(consumer_id):
    ids = [row["consumer_id"] for row in get_all_consumers()]
    assert consumer_id in ids
    assert len(search_consumers("Test User")) == 1
    assert len(search_consumers(TEST_PHONE[:6])) == 1
    assert get_consumer_by_id(consumer_id)["city"] == "Testville"


def test_consumer_not_found():
    assert get_consumer_by_id(99999999) is None
    with pytest.raises(DatabaseError):
        update_consumer(99999999, "A", TEST_PHONE, "", "Road", "City")
    with pytest.raises(DatabaseError):
        delete_consumer(99999999)


def test_duplicate_phone_is_rejected(consumer_id):
    with pytest.raises(DatabaseError) as error:
        add_consumer("Another", TEST_PHONE, "", "Road", "City")
    assert "already registered" in str(error.value)


def test_invalid_consumer_data_is_rejected():
    with pytest.raises(ValueError):
        add_consumer("", "123", "bad", "", "")


def test_consumer_update(consumer_id):
    update_consumer(consumer_id, "New Name", TEST_PHONE_2, "", "New Road", "NewCity")
    record = get_consumer_by_id(consumer_id)
    assert record["name"] == "New Name"
    assert record["phone"] == TEST_PHONE_2
    assert record["email"] is None
    assert record["city"] == "NewCity"


def test_consumer_deletion(consumer_id):
    assert delete_consumer(consumer_id) is True
    assert get_consumer_by_id(consumer_id) is None


def test_cannot_delete_consumer_with_connection(consumer_id, connection_id):
    with pytest.raises(DatabaseError) as error:
        delete_consumer(consumer_id)
    assert "connection" in str(error.value)
    assert get_consumer_by_id(consumer_id) is not None


# ------------------------------- connections -------------------------------
def test_connection_registration_and_retrieval(consumer_id, connection_id):
    record = get_connection_by_id(connection_id)
    assert record["consumer_id"] == consumer_id
    assert record["connection_type"] == "DOMESTIC"
    assert record["status"] == "ACTIVE"
    assert connection_id in [row["connection_id"] for row in get_all_connections()]
    assert len(search_connections("Test User")) == 1


def test_connection_for_unknown_consumer():
    with pytest.raises(DatabaseError):
        add_connection(99999999, "DOMESTIC")


def test_connection_invalid_type(consumer_id):
    with pytest.raises(ValueError):
        add_connection(consumer_id, "INDUSTRIAL")


def test_connection_update(consumer_id, connection_id):
    update_connection(connection_id, consumer_id, "COMMERCIAL", "2026-03-01", "INACTIVE")
    record = get_connection_by_id(connection_id)
    assert record["connection_type"] == "COMMERCIAL"
    assert record["status"] == "INACTIVE"


def test_connection_deletion(connection_id):
    assert delete_connection(connection_id) is True
    assert get_connection_by_id(connection_id) is None


# ------------------------------ meter readings ------------------------------
def test_meter_reading_registration_and_consumption(connection_id):
    reading_id = add_reading(connection_id, 1000, 1100, "2026-05-31")
    record = get_reading_by_id(reading_id)
    assert record["previous_reading"] == 1000
    assert record["current_reading"] == 1100
    assert record["consumption"] == 100  # calculated by MySQL
    assert reading_id in [row["reading_id"] for row in get_all_readings()]


def test_invalid_meter_readings_are_rejected(connection_id):
    with pytest.raises(ValueError):
        add_reading(connection_id, 1100, 1000, "2026-05-31")  # current < previous
    with pytest.raises(ValueError):
        add_reading(connection_id, -1, 10, "2026-05-31")  # negative


def test_reading_for_unknown_connection():
    with pytest.raises(DatabaseError):
        add_reading(99999999, 0, 10, "2026-05-31")


def test_reading_update_recalculates_consumption(connection_id):
    reading_id = add_reading(connection_id, 100, 150, "2026-05-31")
    update_reading(reading_id, connection_id, 100, 180, "2026-06-30")
    assert get_reading_by_id(reading_id)["consumption"] == 80


def test_last_reading_value(connection_id):
    assert get_last_reading_value(connection_id) == 0
    add_reading(connection_id, 10, 40, "2026-05-31")
    add_reading(connection_id, 40, 95, "2026-06-30")
    assert get_last_reading_value(connection_id) == 95


def test_reading_deletion_and_dependent_connection(connection_id):
    reading_id = add_reading(connection_id, 10, 20, "2026-05-31")
    with pytest.raises(DatabaseError) as error:
        delete_connection(connection_id)
    assert "meter reading" in str(error.value)

    assert delete_reading(reading_id) is True
    assert get_reading_by_id(reading_id) is None
    with pytest.raises(DatabaseError):
        delete_reading(reading_id)  # already gone -> "not found"


# ---------------------------- reports and export ----------------------------
def test_reports_work(consumer_id, connection_id):
    add_reading(connection_id, 0, 50, "2026-05-31")

    inner = get_consumer_connection_report()
    left = get_all_consumers_report()
    assert len(left) >= len(inner)

    stats = get_dashboard_stats()
    assert stats["total_consumers"] >= 1
    assert stats["total_readings"] >= 1

    summary = get_consumption_summary()
    assert summary["maximum_consumption"] >= 50

    names = [row["name"] for row in get_consumerwise_consumption()]
    assert "Test User" in names


def test_left_join_includes_consumer_without_connection(consumer_id):
    rows = [r for r in get_all_consumers_report() if r["consumer_id"] == consumer_id]
    assert len(rows) == 1
    assert rows[0]["connection_id"] is None


def test_csv_export_of_consumers(consumer_id):
    df = records_to_dataframe(get_all_consumers())
    csv_text = dataframe_to_csv(df).decode("utf-8-sig")
    assert "consumer_id" in csv_text.splitlines()[0]
    assert TEST_PHONE in csv_text
