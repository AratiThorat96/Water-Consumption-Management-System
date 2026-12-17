"""
app.py  -  Water Consumption Management System (Streamlit frontend)

Run with:   streamlit run app.py

This file only builds the user interface.
All database work is done by the functions in the backend/ folder.
"""

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from backend.connection import (
    add_connection,
    count_connection_readings,
    delete_connection,
    get_all_connections,
    get_connection_by_id,
    get_connection_options,
    search_connections,
    update_connection,
)
from backend.consumer import (
    add_consumer,
    count_consumer_connections,
    delete_consumer,
    get_all_consumers,
    get_consumer_by_id,
    get_consumer_options,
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
    get_recent_readings,
    update_reading,
)
from backend.reports import (
    get_all_consumers_report,
    get_connection_type_counts,
    get_connectionwise_consumption,
    get_consumer_connection_report,
    get_consumerwise_consumption,
    get_consumption_summary,
    get_dashboard_stats,
    get_full_consumption_report,
    get_monthly_consumption,
)
from utils.helpers import dataframe_to_csv, records_to_dataframe
from utils.validators import (
    CONNECTION_STATUSES,
    CONNECTION_TYPES,
    MAX_READING_VALUE,
    calculate_consumption,
)

# Errors that we show to the user as red messages
EXPECTED_ERRORS = (ValueError, DatabaseError)

# ----------------------------------------------------------
# PAGE CONFIGURATION (must be the first Streamlit command)
# ----------------------------------------------------------
st.set_page_config(
    page_title="Water Consumption Management",
    page_icon="💧",
    layout="wide",
)


def load_css():
    """Load assets/style.css so the app gets its water theme."""
    css_file = Path(__file__).parent / "assets" / "style.css"
    if css_file.exists():
        st.markdown(f"<style>{css_file.read_text(encoding='utf-8')}</style>",
                    unsafe_allow_html=True)


# ----------------------------------------------------------
# SMALL UI HELPER FUNCTIONS
# ----------------------------------------------------------
def page_header(icon, title, subtitle):
    """Big blue banner at the top of every page."""
    st.markdown(
        f"""
        <div class="page-header">
            <h1>{icon} {title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def flash(message):
    """Remember a success message so it is shown after the page reloads."""
    st.session_state["flash_message"] = message


def show_flash():
    """Show (and then forget) the remembered success message."""
    message = st.session_state.pop("flash_message", None)
    if message:
        st.success(message, icon="✅")


def form_key(name):
    """Widget key that changes after each successful save.
    A new key = a fresh, empty widget (this is how forms get cleared)."""
    return f"{name}_{st.session_state.get('form_version', 0)}"


def finish_form(message):
    """Call after a successful save: show message, clear forms, reload page."""
    flash(message)
    st.session_state["form_version"] = st.session_state.get("form_version", 0) + 1
    st.rerun()


def section_selector(options, key):
    """Tab-like selector that remembers the chosen section after a reload."""
    choice = st.segmented_control(
        "Section", options, default=options[0], key=key, label_visibility="collapsed"
    )
    return choice or options[0]


def show_table(data):
    """Show a list of dictionaries (or a DataFrame) as an interactive table."""
    dataframe = data if isinstance(data, pd.DataFrame) else records_to_dataframe(data)
    nice = dataframe.copy()
    nice.columns = [str(c).replace("_", " ").title() for c in nice.columns]
    st.dataframe(nice, width="stretch", hide_index=True)


def csv_download_button(data, file_name, label="⬇️ Download CSV", key=None):
    """Download button that exports the table to a CSV file."""
    dataframe = data if isinstance(data, pd.DataFrame) else records_to_dataframe(data)
    st.download_button(
        label,
        data=dataframe_to_csv(dataframe),
        file_name=file_name,
        mime="text/csv",
        key=key,
    )


def money(value):
    """Format a number with commas and 2 decimals."""
    return f"{float(value or 0):,.2f}"


def consumer_dropdown(label, key, selected_id=None):
    """Dropdown of registered consumers. Returns the chosen consumer_id (or None)."""
    consumers = get_consumer_options()
    if not consumers:
        st.warning("No consumers registered yet. Please register a consumer first.")
        return None
    ids = [c["consumer_id"] for c in consumers]
    labels = {c["consumer_id"]: f"{c['consumer_id']} - {c['name']} ({c['phone']})"
              for c in consumers}
    index = ids.index(selected_id) if selected_id in ids else 0
    return st.selectbox(label, ids, index=index, format_func=lambda i: labels[i], key=key)


def connection_dropdown(label, key, selected_id=None):
    """Dropdown of water connections. Returns the chosen connection_id (or None)."""
    connections = get_connection_options()
    if not connections:
        st.warning("No water connections yet. Please add a connection first.")
        return None
    ids = [c["connection_id"] for c in connections]
    labels = {
        c["connection_id"]: (f"Connection {c['connection_id']} - {c['consumer_name']} "
                             f"({c['connection_type']}, {c['status']})")
        for c in connections
    }
    index = ids.index(selected_id) if selected_id in ids else 0
    return st.selectbox(label, ids, index=index, format_func=lambda i: labels[i], key=key)


# ==========================================================
# PAGE 1: DASHBOARD
# ==========================================================
def page_dashboard():
    page_header("📊", "Dashboard", "Live overview of consumers, connections and water usage")

    stats = get_dashboard_stats()

    row1 = st.columns(4)
    row1[0].metric("👥 Registered Consumers", f"{stats['total_consumers']:,}")
    row1[1].metric("🚰 Water Connections", f"{stats['total_connections']:,}")
    row1[2].metric("📟 Meter Readings", f"{stats['total_readings']:,}")
    row1[3].metric("💧 Total Consumption", money(stats["total_consumption"]))

    st.write("")
    row2 = st.columns(4)
    row2[0].metric("📈 Average Consumption", money(stats["average_consumption"]))
    row2[1].metric("🟢 Active Connections", f"{stats['active_connections']:,}")
    row2[2].metric("🔴 Inactive Connections", f"{stats['inactive_connections']:,}")
    total = stats["total_connections"]
    active_percent = (stats["active_connections"] / total * 100) if total else 0
    row2[3].metric("✅ Active Rate", f"{active_percent:.0f}%")

    st.divider()

    left, right = st.columns(2)
    with left:
        st.subheader("📅 Monthly Water Consumption")
        monthly = get_monthly_consumption()
        if monthly:
            chart_data = pd.DataFrame(monthly).set_index("month")
            st.bar_chart(chart_data, color="#0077B6")
        else:
            st.info("No meter readings yet.")

    with right:
        st.subheader("🏷️ Connections by Type")
        types = get_connection_type_counts()
        if types:
            chart_data = pd.DataFrame(types).set_index("connection_type")
            st.bar_chart(chart_data, color="#00B4D8")
        else:
            st.info("No connections yet.")

    st.subheader("🏆 Top 5 Consumers by Water Usage")
    top = [row for row in get_consumerwise_consumption() if row["total_consumption"] > 0][:5]
    if top:
        chart_data = pd.DataFrame(top).set_index("name")[["total_consumption"]]
        st.bar_chart(chart_data, color="#0096C7", horizontal=True)
    else:
        st.info("No consumption data yet.")

    st.divider()
    st.subheader("🕒 Recent Meter Readings")
    recent = get_recent_readings(10)
    if recent:
        show_table(recent)
    else:
        st.info("No meter readings available.")


# ==========================================================
# PAGE 2: CONSUMER MANAGEMENT
# ==========================================================
def page_consumers():
    page_header("👥", "Consumer Management", "Register, search, update and delete consumers")
    show_flash()

    section = section_selector(
        ["➕ Register", "📋 View & Search", "✏️ Update", "🗑️ Delete"], key="consumer_section"
    )

    # ---------------- REGISTER ----------------
    if section == "➕ Register":
        st.subheader("Register a New Consumer")
        with st.form("add_consumer_form"):
            col1, col2 = st.columns(2)
            name = col1.text_input("Consumer Name *", key=form_key("c_add_name"))
            phone = col2.text_input("Phone Number * (10 digits)", max_chars=10,
                                    key=form_key("c_add_phone"))
            email = col1.text_input("Email (optional)", key=form_key("c_add_email"))
            city = col2.text_input("City *", key=form_key("c_add_city"))
            address = st.text_input("Address *", key=form_key("c_add_address"))
            reg_date = st.date_input("Registration Date", value=date.today(),
                                     key=form_key("c_add_date"))
            submitted = st.form_submit_button("Register Consumer", type="primary")

        if submitted:
            try:
                new_id = add_consumer(name, phone, email, address, city, reg_date)
                finish_form(f"Consumer registered successfully! Consumer ID = {new_id}")
            except EXPECTED_ERRORS as error:
                st.error(str(error))

    # ---------------- VIEW & SEARCH ----------------
    elif section == "📋 View & Search":
        st.subheader("Consumer Records")
        mode = st.radio("Search by", ["Show all", "Consumer ID", "Name or Phone"],
                        horizontal=True, key="consumer_search_mode")
        records = []
        try:
            if mode == "Show all":
                records = get_all_consumers()
            elif mode == "Consumer ID":
                text = st.text_input("Enter Consumer ID", key="consumer_search_id")
                if text.strip() == "":
                    st.info("Type a Consumer ID to search.")
                elif not text.strip().isdigit():
                    st.error("Consumer ID must be a number.")
                else:
                    record = get_consumer_by_id(int(text))
                    records = [record] if record else []
                    if not records:
                        st.warning(f"No consumer found with ID {text}.")
            else:
                text = st.text_input("Enter name or phone number", key="consumer_search_text")
                if text.strip() == "":
                    st.info("Type a name or phone number to search.")
                else:
                    records = search_consumers(text)
                    if not records:
                        st.warning("No matching consumers found.")
        except EXPECTED_ERRORS as error:
            st.error(str(error))

        if records:
            st.caption(f"{len(records)} record(s) found")
            show_table(records)
            csv_download_button(records, "consumers.csv", "⬇️ Export Consumers to CSV")
        elif mode == "Show all":
            st.info("No consumers registered yet.")

    # ---------------- UPDATE ----------------
    elif section == "✏️ Update":
        st.subheader("Update Consumer Details")
        consumer_id = consumer_dropdown("Select Consumer", key="c_upd_select")
        if consumer_id is not None:
            record = get_consumer_by_id(consumer_id)
            if record is None:
                st.error("Consumer not found.")
            else:
                suffix = f"{consumer_id}"
                with st.form("update_consumer_form"):
                    col1, col2 = st.columns(2)
                    name = col1.text_input("Consumer Name *", value=record["name"],
                                           key=form_key(f"c_upd_name_{suffix}"))
                    phone = col2.text_input("Phone Number * (10 digits)", value=record["phone"],
                                            max_chars=10, key=form_key(f"c_upd_phone_{suffix}"))
                    email = col1.text_input("Email (optional)", value=record["email"] or "",
                                            key=form_key(f"c_upd_email_{suffix}"))
                    city = col2.text_input("City *", value=record["city"],
                                           key=form_key(f"c_upd_city_{suffix}"))
                    address = st.text_input("Address *", value=record["address"],
                                            key=form_key(f"c_upd_address_{suffix}"))
                    submitted = st.form_submit_button("Update Consumer", type="primary")

                if submitted:
                    try:
                        update_consumer(consumer_id, name, phone, email, address, city)
                        finish_form(f"Consumer {consumer_id} updated successfully!")
                    except EXPECTED_ERRORS as error:
                        st.error(str(error))

    # ---------------- DELETE ----------------
    else:
        st.subheader("Delete a Consumer")
        consumer_id = consumer_dropdown("Select Consumer to delete", key="c_del_select")
        if consumer_id is not None:
            record = get_consumer_by_id(consumer_id)
            if record:
                show_table([record])
                total = count_consumer_connections(consumer_id)
                if total > 0:
                    st.warning(f"This consumer has {total} water connection(s) and cannot be "
                               "deleted. Delete those connections first.")
                with st.form("delete_consumer_form"):
                    confirm = st.checkbox("Yes, I want to permanently delete this consumer",
                                          key=form_key("c_del_confirm"))
                    submitted = st.form_submit_button("Delete Consumer", type="primary",
                                                      disabled=total > 0)
                if submitted:
                    if not confirm:
                        st.error("Please tick the confirmation box first.")
                    else:
                        try:
                            delete_consumer(consumer_id)
                            finish_form(f"Consumer {consumer_id} deleted successfully!")
                        except EXPECTED_ERRORS as error:
                            st.error(str(error))


# ==========================================================
# PAGE 3: CONNECTION MANAGEMENT
# ==========================================================
def page_connections():
    page_header("🚰", "Water Connection Management",
                "Link water connections to registered consumers")
    show_flash()

    section = section_selector(
        ["➕ Add Connection", "📋 View & Search", "✏️ Update", "🗑️ Delete"],
        key="connection_section",
    )

    # ---------------- ADD ----------------
    if section == "➕ Add Connection":
        st.subheader("Add a New Water Connection")
        consumer_id = consumer_dropdown("Select Consumer *", key=form_key("cn_add_consumer"))
        if consumer_id is not None:
            with st.form("add_connection_form"):
                col1, col2, col3 = st.columns(3)
                connection_type = col1.selectbox("Connection Type *", CONNECTION_TYPES,
                                                 key=form_key("cn_add_type"))
                connection_date = col2.date_input("Connection Date *", value=date.today(),
                                                  key=form_key("cn_add_date"))
                status = col3.selectbox("Status *", CONNECTION_STATUSES,
                                        key=form_key("cn_add_status"))
                submitted = st.form_submit_button("Add Connection", type="primary")

            if submitted:
                try:
                    new_id = add_connection(consumer_id, connection_type, connection_date, status)
                    finish_form(f"Connection added successfully! Connection ID = {new_id}")
                except EXPECTED_ERRORS as error:
                    st.error(str(error))

    # ---------------- VIEW & SEARCH ----------------
    elif section == "📋 View & Search":
        st.subheader("Connection Records")
        keyword = st.text_input(
            "Search (connection ID, consumer name, phone, type or status)",
            placeholder="Leave empty to show all connections",
            key="connection_search_text",
        )
        records = []
        try:
            records = search_connections(keyword) if keyword.strip() else get_all_connections()
        except EXPECTED_ERRORS as error:
            st.error(str(error))

        if records:
            st.caption(f"{len(records)} record(s) found")
            show_table(records)
            csv_download_button(records, "connections.csv", "⬇️ Export Connections to CSV")
        elif keyword.strip():
            st.warning("No matching connections found.")
        else:
            st.info("No connections found.")

    # ---------------- UPDATE ----------------
    elif section == "✏️ Update":
        st.subheader("Update a Connection")
        connection_id = connection_dropdown("Select Connection", key="cn_upd_select")
        if connection_id is not None:
            record = get_connection_by_id(connection_id)
            if record is None:
                st.error("Connection not found.")
            else:
                suffix = f"{connection_id}"
                consumer_id = consumer_dropdown(
                    "Consumer", key=form_key(f"cn_upd_consumer_{suffix}"),
                    selected_id=record["consumer_id"],
                )
                with st.form("update_connection_form"):
                    col1, col2, col3 = st.columns(3)
                    connection_type = col1.selectbox(
                        "Connection Type *", CONNECTION_TYPES,
                        index=CONNECTION_TYPES.index(record["connection_type"]),
                        key=form_key(f"cn_upd_type_{suffix}"))
                    connection_date = col2.date_input(
                        "Connection Date *", value=record["connection_date"],
                        key=form_key(f"cn_upd_date_{suffix}"))
                    status = col3.selectbox(
                        "Status *", CONNECTION_STATUSES,
                        index=CONNECTION_STATUSES.index(record["status"]),
                        key=form_key(f"cn_upd_status_{suffix}"))
                    submitted = st.form_submit_button("Update Connection", type="primary")

                if submitted:
                    try:
                        update_connection(connection_id, consumer_id, connection_type,
                                          connection_date, status)
                        finish_form(f"Connection {connection_id} updated successfully!")
                    except EXPECTED_ERRORS as error:
                        st.error(str(error))

    # ---------------- DELETE ----------------
    else:
        st.subheader("Delete a Connection")
        connection_id = connection_dropdown("Select Connection to delete", key="cn_del_select")
        if connection_id is not None:
            record = get_connection_by_id(connection_id)
            if record:
                show_table([record])
                total = count_connection_readings(connection_id)
                if total > 0:
                    st.warning(f"This connection has {total} meter reading(s) and cannot be "
                               "deleted. Delete those readings first.")
                with st.form("delete_connection_form"):
                    confirm = st.checkbox("Yes, I want to permanently delete this connection",
                                          key=form_key("cn_del_confirm"))
                    submitted = st.form_submit_button("Delete Connection", type="primary",
                                                      disabled=total > 0)
                if submitted:
                    if not confirm:
                        st.error("Please tick the confirmation box first.")
                    else:
                        try:
                            delete_connection(connection_id)
                            finish_form(f"Connection {connection_id} deleted successfully!")
                        except EXPECTED_ERRORS as error:
                            st.error(str(error))


# ==========================================================
# PAGE 4: METER READING MANAGEMENT
# ==========================================================
def reading_number_input(label, value, key):
    """Number input for meter readings (0 to 99,999,999.99)."""
    return st.number_input(label, min_value=0.0, max_value=MAX_READING_VALUE,
                           value=float(value), step=1.0, format="%.2f", key=key)


def page_readings():
    page_header("📟", "Meter Reading Management",
                "Record monthly readings - consumption is calculated automatically")
    show_flash()

    section = section_selector(
        ["➕ Add Reading", "📋 View & Search", "✏️ Update", "🗑️ Delete"],
        key="reading_section",
    )

    # ---------------- ADD ----------------
    if section == "➕ Add Reading":
        st.subheader("Add a Monthly Meter Reading")
        connection_id = connection_dropdown("Select Connection *", key=form_key("mr_add_conn"))
        if connection_id is not None:
            last_value = get_last_reading_value(connection_id)
            st.info(f"Last recorded reading for this connection: **{money(last_value)}** "
                    "(used as the default Previous Reading)")
            suffix = f"{connection_id}"
            with st.form("add_reading_form"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    previous = reading_number_input("Previous Reading *", last_value,
                                                    form_key(f"mr_add_prev_{suffix}"))
                with col2:
                    current = reading_number_input("Current Reading *", last_value,
                                                   form_key(f"mr_add_curr_{suffix}"))
                reading_date = col3.date_input("Reading Date *", value=date.today(),
                                               key=form_key("mr_add_date"))
                submitted = st.form_submit_button("Save Reading", type="primary")

            if submitted:
                try:
                    new_id = add_reading(connection_id, previous, current, reading_date)
                    used = calculate_consumption(previous, current)
                    finish_form(f"Meter reading saved! Reading ID = {new_id}, "
                                f"Consumption = {money(used)}")
                except EXPECTED_ERRORS as error:
                    st.error(str(error))

    # ---------------- VIEW & SEARCH ----------------
    elif section == "📋 View & Search":
        st.subheader("Meter Reading Records")
        text = st.text_input("Search by Reading ID",
                             placeholder="Leave empty to show all readings",
                             key="reading_search_id")
        records = []
        try:
            if text.strip() == "":
                records = get_all_readings()
            elif not text.strip().isdigit():
                st.error("Reading ID must be a number.")
            else:
                record = get_reading_by_id(int(text))
                records = [record] if record else []
                if not records:
                    st.warning(f"No reading found with ID {text}.")
        except EXPECTED_ERRORS as error:
            st.error(str(error))

        if records:
            st.caption(f"{len(records)} record(s) found")
            show_table(records)
            csv_download_button(records, "meter_readings.csv", "⬇️ Export Readings to CSV")
        elif text.strip() == "":
            st.info("No meter readings found.")

    # ---------------- UPDATE ----------------
    elif section == "✏️ Update":
        st.subheader("Update a Meter Reading")
        readings = get_all_readings()
        if not readings:
            st.info("No meter readings to update.")
            return
        ids = [r["reading_id"] for r in readings]
        labels = {r["reading_id"]: (f"Reading {r['reading_id']} - {r['consumer_name']} - "
                                    f"Connection {r['connection_id']} - {r['reading_date']}")
                  for r in readings}
        reading_id = st.selectbox("Select Reading", ids, format_func=lambda i: labels[i],
                                  key="mr_upd_select")
        record = get_reading_by_id(reading_id)
        if record is None:
            st.error("Reading not found.")
            return

        suffix = f"{reading_id}"
        connection_id = connection_dropdown(
            "Connection", key=form_key(f"mr_upd_conn_{suffix}"),
            selected_id=record["connection_id"])
        with st.form("update_reading_form"):
            col1, col2, col3 = st.columns(3)
            with col1:
                previous = reading_number_input("Previous Reading *", record["previous_reading"],
                                                form_key(f"mr_upd_prev_{suffix}"))
            with col2:
                current = reading_number_input("Current Reading *", record["current_reading"],
                                               form_key(f"mr_upd_curr_{suffix}"))
            reading_date = col3.date_input("Reading Date *", value=record["reading_date"],
                                           key=form_key(f"mr_upd_date_{suffix}"))
            submitted = st.form_submit_button("Update Reading", type="primary")

        if submitted:
            try:
                update_reading(reading_id, connection_id, previous, current, reading_date)
                finish_form(f"Reading {reading_id} updated successfully!")
            except EXPECTED_ERRORS as error:
                st.error(str(error))

    # ---------------- DELETE ----------------
    else:
        st.subheader("Delete a Meter Reading")
        readings = get_all_readings()
        if not readings:
            st.info("No meter readings to delete.")
            return
        ids = [r["reading_id"] for r in readings]
        labels = {r["reading_id"]: (f"Reading {r['reading_id']} - {r['consumer_name']} - "
                                    f"Connection {r['connection_id']} - {r['reading_date']}")
                  for r in readings}
        reading_id = st.selectbox("Select Reading to delete", ids,
                                  format_func=lambda i: labels[i], key="mr_del_select")
        record = get_reading_by_id(reading_id)
        if record:
            show_table([record])
            with st.form("delete_reading_form"):
                confirm = st.checkbox("Yes, I want to permanently delete this reading",
                                      key=form_key("mr_del_confirm"))
                submitted = st.form_submit_button("Delete Reading", type="primary")
            if submitted:
                if not confirm:
                    st.error("Please tick the confirmation box first.")
                else:
                    try:
                        delete_reading(reading_id)
                        finish_form(f"Reading {reading_id} deleted successfully!")
                    except EXPECTED_ERRORS as error:
                        st.error(str(error))


# ==========================================================
# PAGE 5: REPORTS
# ==========================================================
def page_reports():
    page_header("📑", "Reports", "SQL JOIN reports and water consumption statistics")

    summary = get_consumption_summary()
    cols = st.columns(4)
    cols[0].metric("💧 Total Consumption", money(summary["total_consumption"]))
    cols[1].metric("📈 Average Consumption", money(summary["average_consumption"]))
    cols[2].metric("🔺 Maximum Consumption", money(summary["maximum_consumption"]))
    cols[3].metric("🔻 Minimum Consumption", money(summary["minimum_consumption"]))

    st.divider()

    reports = {
        "1. Consumer & Connection Details (INNER JOIN)": (
            get_consumer_connection_report, "consumer_connection_report.csv",
            "Only consumers that have at least one connection."),
        "2. All Consumers incl. Without Connections (LEFT JOIN)": (
            get_all_consumers_report, "all_consumers_report.csv",
            "Every consumer is listed. Empty connection columns mean 'no connection yet'."),
        "3. Consumer-wise Water Consumption": (
            get_consumerwise_consumption, "consumerwise_consumption.csv",
            "Total, average and maximum consumption for each consumer."),
        "4. Connection-wise Water Consumption": (
            get_connectionwise_consumption, "connectionwise_consumption.csv",
            "Total, average and maximum consumption for each connection."),
        "5. Full Consumption Details (3-table JOIN)": (
            get_full_consumption_report, "full_consumption_report.csv",
            "Consumer + connection + every meter reading."),
    }

    choice = st.selectbox("Select a report", list(reports.keys()))
    function, file_name, description = reports[choice]
    st.caption(description)

    records = function()
    if records:
        st.caption(f"{len(records)} row(s)")
        show_table(records)
        csv_download_button(records, file_name, "⬇️ Export Report to CSV")
    else:
        st.info("This report has no data yet.")


# ==========================================================
# PAGE 6: ABOUT PROJECT
# ==========================================================
def page_about():
    page_header("ℹ️", "About Project", "Water Consumption Management System")

    st.markdown(
        """
        <div class="info-card">
        <h4>💧 Project Purpose</h4>
        A water supply department uses this application to register consumers,
        maintain water connections and record monthly meter readings.
        Water consumption is calculated automatically by MySQL.
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            """
            <div class="info-card">
            <h4>🧰 Technology Stack</h4>
            <ul>
              <li><b>Frontend:</b> Python Streamlit</li>
              <li><b>Backend:</b> Python functions</li>
              <li><b>Database:</b> MySQL 8.0+</li>
              <li><b>Connector:</b> mysql-connector-python</li>
              <li><b>Data handling:</b> Pandas</li>
            </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
            <div class="info-card">
            <h4>🧩 Modules</h4>
            <ul>
              <li>Dashboard</li>
              <li>Consumer Management (CRUD + CSV export)</li>
              <li>Water Connection Management (CRUD)</li>
              <li>Meter Reading Management (CRUD)</li>
              <li>Reports (INNER JOIN, LEFT JOIN, aggregates, CSV)</li>
            </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("🗄️ Database Design")
    st.code(
        """consumers (1) ───< connections (1) ───< meter_readings

consumers       : consumer_id (PK), name, phone (UNIQUE), email,
                  address, city, registration_date
connections     : connection_id (PK), consumer_id (FK), connection_type,
                  connection_date, status
meter_readings  : reading_id (PK), connection_id (FK), previous_reading,
                  current_reading, reading_date,
                  consumption = current_reading - previous_reading (auto)""",
        language="text",
    )

    st.subheader("🔄 How It Works")
    st.markdown(
        """
        1. **Streamlit** collects the data typed by the user.
        2. A **Python function** in the `backend/` folder validates it.
        3. The function runs a **parameterised SQL query** through MySQL Connector/Python.
        4. **MySQL** stores or returns the data.
        5. **Streamlit** shows the result in tables, charts and messages.
        """
    )


# ==========================================================
# MAIN: sidebar navigation
# ==========================================================
PAGES = {
    "📊 Dashboard": page_dashboard,
    "👥 Consumer Management": page_consumers,
    "🚰 Connection Management": page_connections,
    "📟 Meter Reading Management": page_readings,
    "📑 Reports": page_reports,
    "ℹ️ About Project": page_about,
}


def main():
    load_css()

    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="logo">💧</div>
                <div class="title">Water Consumption<br>Management</div>
                <div class="subtitle">Python • MySQL • Streamlit</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        selected = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")
        st.divider()

    # Make sure MySQL works before drawing any page
    connected, message = check_connection()
    with st.sidebar:
        if connected:
            st.success("Database connected", icon="🟢")
        else:
            st.error("Database not connected", icon="🔴")
        st.caption("Water Consumption Management System")

    if not connected:
        page_header("⚠️", "Database Problem", "The application cannot reach MySQL")
        st.error(message)
        st.info("Fix the problem, then reload this page (press R or refresh the browser).\n\n"
                "Checklist: MySQL Server is running • .env file has the correct password • "
                "database/database.sql was executed in MySQL Workbench.")
        st.stop()

    try:
        PAGES[selected]()
    except DatabaseError as error:
        st.error(str(error))


main()
