# 💧 Water Consumption Management System

A beginner-friendly capstone project built with **Python + MySQL + Streamlit**.
A water supply department can register consumers, manage water connections,
record monthly meter readings and view reports.

| Layer | Technology |
|-------|-----------|
| Frontend | Python Streamlit |
| Backend | Python (plain functions) |
| Database | MySQL 8.0+ |
| Connector | mysql-connector-python |
| Data handling | Pandas |

---

## ✨ Features

* **Dashboard** – metric cards (consumers, connections, readings, total / average consumption, active / inactive connections), charts and recent readings.
* **Consumer Management** – register, view, search (by ID, name or phone), update, delete, export to CSV.
* **Connection Management** – add, view, search, update, delete. Consumers are chosen from a dropdown.
* **Meter Reading Management** – add, view, search by Reading ID, update, delete. Consumption is calculated automatically by MySQL (`current_reading - previous_reading`).
* **Reports** – INNER JOIN report, LEFT JOIN report, consumer-wise and connection-wise consumption, total / average / maximum consumption, CSV export.
* **About Project** page.

---

## 📁 Project Structure

```
water_consumption_project/
├── app.py                  <- Streamlit user interface (run this file)
├── test_db.py              <- quick MySQL connection test
├── conftest.py             <- lets pytest find the project folders
├── requirements.txt
├── .env.example            <- copy to ".env" and add your MySQL password
├── .gitignore
├── backend/
│   ├── db.py               <- MySQL connection + friendly error messages
│   ├── operations.py       <- run_query() / run_command() (commit & rollback)
│   ├── consumer.py         <- consumer CRUD
│   ├── connection.py       <- water connection CRUD
│   ├── meter_reading.py    <- meter reading CRUD
│   └── reports.py          <- JOIN / aggregate reports + dashboard numbers
├── database/
│   └── database.sql        <- creates water_db, tables and sample data
├── config/config.py        <- reads the .env file
├── utils/
│   ├── validators.py       <- phone / email / reading validation
│   └── helpers.py          <- Pandas + CSV helpers
├── assets/style.css        <- blue / white / cyan water theme
├── .streamlit/config.toml  <- Streamlit theme colours
└── tests/
    ├── test_validators.py  <- tests that need no database
    └── test_backend.py     <- tests that use MySQL (auto-skipped if MySQL is off)
```

---

## 🚀 How to Run on Windows with VS Code

### Step 1: Install Python
1. Go to <https://www.python.org/downloads/> and download Python **3.10 or newer**.
2. Run the installer and **tick "Add python.exe to PATH"** on the first screen, then click *Install Now*.
3. Open *Command Prompt* and check: `python --version`

### Step 2: Install MySQL Server and MySQL Workbench
1. Go to <https://dev.mysql.com/downloads/installer/> and download **MySQL Installer for Windows**.
2. Choose **Custom** (or "Developer Default") and install **MySQL Server 8.0+** and **MySQL Workbench**.
3. During setup you will be asked to create a password for the `root` user. **Remember it – you need it in Step 8.**
4. Leave the port as `3306` and finish the installation. MySQL starts automatically as a Windows service.
5. Install **Visual Studio Code** from <https://code.visualstudio.com/> and its **Python** extension (Extensions icon → search "Python").

### Step 3: Open the project folder in VS Code
Extract the ZIP file, then in VS Code choose **File → Open Folder…** and select the `water_consumption_project` folder.

### Step 4: Open the terminal
In VS Code choose **Terminal → New Terminal**.
(If the terminal opens in *PowerShell* and you get errors in Step 6, switch to *Command Prompt* using the drop-down arrow next to the **+** icon.)

### Step 5: Create a virtual environment
```
python -m venv .venv
```

### Step 6: Activate it
```
.venv\Scripts\activate
```
You should now see `(.venv)` at the start of the terminal line.
If VS Code asks "We noticed a new environment…", click **Yes**.

### Step 7: Install dependencies
```
pip install -r requirements.txt
```

### Step 8: Configure the `.env` file
1. In the VS Code Explorer, right-click `.env.example` → **Copy**, then right-click in an empty area → **Paste**, and rename the copy to **`.env`** (exactly, with the dot).
2. Open `.env` and enter your own MySQL password:

```
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password_here
DB_NAME=water_db
```
Do not add quotes or spaces around the values. Save the file (Ctrl+S).

### Step 9: Set up the database safely

`database/database.sql` drops and recreates the `consumers`, `connections` and
`meter_readings` tables before inserting sample rows. **Do not run this script
against a database that contains data you need.** Back up the database and
verify that the tables are empty before executing it. The application does not
run this script or modify the schema automatically.

1. Open **MySQL Workbench** and double-click your local connection (usually *Local instance MySQL80*). Enter the root password.
2. Before running the script, inspect the existing `water_db` database and confirm that it is empty or that its contents are safely backed up.
3. Only for a new/empty database, choose **File → Open SQL Script…**, select `database/database.sql`, and execute it.
4. In the left *Schemas* panel click the refresh icon – you should see `water_db` with the tables `consumers`, `connections` and `meter_readings`.

### Step 10: Test the MySQL connection
```
python test_db.py
```
Expected output:
```
MySQL Connected Successfully!
```
If you see `Connection FAILED`, read the message – it tells you what to fix (see *Common Errors* below).

### Step 11: Start the application
```
streamlit run app.py
```

### Step 12: Open the application in the browser
Streamlit opens your browser automatically. If it does not, open
**<http://localhost:8501>** in Chrome, Edge or Firefox.
Use the sidebar to move between **Dashboard, Consumer Management, Connection Management, Meter Reading Management, Reports** and **About Project**.
To stop the app, click the terminal and press **Ctrl + C**.

---

## 🧪 Running the Tests

```
pytest -v
```

* `tests/test_validators.py` – phone, email, readings, consumption formula and CSV export (no database needed).
* `tests/test_backend.py` – database connectivity, consumer create / read / update / delete, connections, meter readings, automatic consumption, invalid readings, reports and CSV export. These tests create their own temporary records (phone numbers starting with `1000`) and remove them afterwards, so your sample data stays safe. If MySQL is not running they are skipped.

---

## 🧭 Quick Usage Guide

1. **Register a consumer** → *Consumer Management → Register*.
2. **Add a connection** → *Connection Management → Add Connection* (pick the consumer from the dropdown).
3. **Record a reading** → *Meter Reading Management → Add Reading* (pick the connection; the previous reading is filled in for you).
4. **View reports / export CSV** → *Reports*.

### Rules built into the application
* Name, phone, address and city are mandatory; email is optional but must be valid when given.
* Phone must be exactly 10 digits and unique.
* Current reading ≥ previous reading; neither can be negative.
* A consumer who still has connections cannot be deleted.
* A connection that still has meter readings cannot be deleted.
  (Delete child records first: readings → connections → consumers.)

---

## 🛠️ Common Errors and Solutions

| Problem / message | Solution |
|---|---|
| `'python' is not recognized…` | Python is not in PATH. Re-run the Python installer, choose *Modify*, and tick **Add Python to PATH** (or reinstall). Restart VS Code. |
| `.venv\Scripts\activate` – *running scripts is disabled on this system* (PowerShell) | Use **Command Prompt** in the VS Code terminal, or run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again. |
| `'streamlit' is not recognized` | The virtual environment is not active. Run `.venv\Scripts\activate`, then `pip install -r requirements.txt`. |
| `ModuleNotFoundError: No module named 'backend'` | Run commands from the **project root folder** (the folder that contains `app.py`), not from inside `backend/`. |
| `ModuleNotFoundError: dotenv / mysql / pandas` | Dependencies are missing. Activate `.venv` and run `pip install -r requirements.txt`. |
| **Access denied: the MySQL username or password is wrong** | Open `.env` and correct `DB_USER` / `DB_PASSWORD`. Check there are no extra spaces or quotes. Restart the app after saving. |
| **Database not found** | Run `database/database.sql` in MySQL Workbench (Step 9) and check `DB_NAME=water_db`. |
| **Cannot connect to MySQL** | MySQL Server is not running. Press `Win + R`, type `services.msc`, find **MySQL80**, right-click → **Start**. Also verify `DB_PORT=3306`. |
| *Authentication plugin 'caching_sha2_password' cannot be loaded* | Upgrade the connector: `pip install --upgrade mysql-connector-python`. |
| **Tables are missing or outdated** | Execute `database/database.sql` again. |
| **Phone number is already registered** | The phone column is UNIQUE – use a different number. |
| *Cannot delete… connection / meter reading exists* | Delete the dependent records first (readings → connections → consumers). |
| `Port 8501 is already in use` | Close the other Streamlit window, or run `streamlit run app.py --server.port 8502`. |
| Changes to `.env` are not applied | Stop Streamlit (Ctrl+C) and start it again. |
| VS Code shows yellow import warnings | Press `Ctrl+Shift+P` → **Python: Select Interpreter** → choose the one inside `.venv`. |

---

## 🔒 Security Notes
* The MySQL password lives only in `.env`, which is excluded from Git by `.gitignore`.
* Every SQL query is parameterised (`%s`) – this prevents SQL injection.
* Every database function closes its cursor and connection in a `finally` block; failed changes are rolled back.

Happy learning! 💧
