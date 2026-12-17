"""
backend/reports.py
------------------
SQL reports (JOINs and aggregate functions) and dashboard statistics.
All functions return a list of dictionaries.
"""

from backend.operations import run_query, run_query_one


# ----------------------------------------------------------
# Dashboard
# ----------------------------------------------------------
def get_dashboard_stats():
    """All numbers shown in the dashboard metric cards (one SQL query)."""
    query = """
        SELECT
            (SELECT COUNT(*) FROM consumers)                               AS total_consumers,
            (SELECT COUNT(*) FROM connections)                             AS total_connections,
            (SELECT COUNT(*) FROM meter_readings)                          AS total_readings,
            (SELECT COALESCE(SUM(consumption), 0) FROM meter_readings)     AS total_consumption,
            (SELECT COALESCE(AVG(consumption), 0) FROM meter_readings)     AS average_consumption,
            (SELECT COUNT(*) FROM connections WHERE status = 'ACTIVE')     AS active_connections,
            (SELECT COUNT(*) FROM connections WHERE status = 'INACTIVE')   AS inactive_connections
    """
    return run_query_one(query)


def get_monthly_consumption():
    """Total consumption for every month (for the dashboard chart)."""
    query = """
        SELECT
            DATE_FORMAT(reading_date, '%Y-%m') AS month,
            SUM(consumption)                   AS total_consumption
        FROM meter_readings
        GROUP BY DATE_FORMAT(reading_date, '%Y-%m')
        ORDER BY month
    """
    return run_query(query)


def get_connection_type_counts():
    """Number of connections per type (DOMESTIC / COMMERCIAL)."""
    query = """
        SELECT connection_type, COUNT(*) AS total
        FROM connections
        GROUP BY connection_type
        ORDER BY connection_type
    """
    return run_query(query)


# ----------------------------------------------------------
# Reports page
# ----------------------------------------------------------
def get_consumer_connection_report():
    """INNER JOIN: consumers that HAVE at least one connection."""
    query = """
        SELECT
            c.consumer_id,
            c.name,
            c.phone,
            c.city,
            cn.connection_id,
            cn.connection_type,
            cn.connection_date,
            cn.status
        FROM consumers c
        INNER JOIN connections cn ON c.consumer_id = cn.consumer_id
        ORDER BY c.consumer_id, cn.connection_id
    """
    return run_query(query)


def get_all_consumers_report():
    """LEFT JOIN: ALL consumers, including those without a connection."""
    query = """
        SELECT
            c.consumer_id,
            c.name,
            c.phone,
            c.city,
            cn.connection_id,
            cn.connection_type,
            cn.status
        FROM consumers c
        LEFT JOIN connections cn ON c.consumer_id = cn.consumer_id
        ORDER BY c.consumer_id, cn.connection_id
    """
    return run_query(query)


def get_consumerwise_consumption():
    """Total / average / maximum consumption of every consumer."""
    query = """
        SELECT
            c.consumer_id,
            c.name,
            c.city,
            COUNT(DISTINCT cn.connection_id)        AS total_connections,
            COUNT(mr.reading_id)                    AS total_readings,
            COALESCE(SUM(mr.consumption), 0)        AS total_consumption,
            COALESCE(AVG(mr.consumption), 0)        AS average_consumption,
            COALESCE(MAX(mr.consumption), 0)        AS maximum_consumption
        FROM consumers c
        LEFT JOIN connections cn ON c.consumer_id = cn.consumer_id
        LEFT JOIN meter_readings mr ON cn.connection_id = mr.connection_id
        GROUP BY c.consumer_id, c.name, c.city
        ORDER BY total_consumption DESC, c.name
    """
    return run_query(query)


def get_connectionwise_consumption():
    """Total / average / maximum consumption of every connection."""
    query = """
        SELECT
            cn.connection_id,
            c.name                                  AS consumer_name,
            cn.connection_type,
            cn.status,
            COUNT(mr.reading_id)                    AS total_readings,
            COALESCE(SUM(mr.consumption), 0)        AS total_consumption,
            COALESCE(AVG(mr.consumption), 0)        AS average_consumption,
            COALESCE(MAX(mr.consumption), 0)        AS maximum_consumption
        FROM connections cn
        INNER JOIN consumers c ON cn.consumer_id = c.consumer_id
        LEFT JOIN meter_readings mr ON cn.connection_id = mr.connection_id
        GROUP BY cn.connection_id, c.name, cn.connection_type, cn.status
        ORDER BY total_consumption DESC, cn.connection_id
    """
    return run_query(query)


def get_consumption_summary():
    """Overall total, average, maximum and minimum water consumption."""
    query = """
        SELECT
            COUNT(*)                          AS total_readings,
            COALESCE(SUM(consumption), 0)     AS total_consumption,
            COALESCE(AVG(consumption), 0)     AS average_consumption,
            COALESCE(MAX(consumption), 0)     AS maximum_consumption,
            COALESCE(MIN(consumption), 0)     AS minimum_consumption
        FROM meter_readings
    """
    return run_query_one(query)


def get_full_consumption_report():
    """Three-table JOIN: consumer + connection + every reading."""
    query = """
        SELECT
            c.name,
            cn.connection_id,
            cn.connection_type,
            mr.previous_reading,
            mr.current_reading,
            mr.consumption,
            mr.reading_date
        FROM consumers c
        INNER JOIN connections cn ON c.consumer_id = cn.consumer_id
        INNER JOIN meter_readings mr ON cn.connection_id = mr.connection_id
        ORDER BY mr.reading_date DESC, mr.reading_id DESC
    """
    return run_query(query)
