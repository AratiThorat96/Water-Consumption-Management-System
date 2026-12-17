"""
config/config.py
----------------
Reads the MySQL settings from the .env file.

Passwords are NEVER written inside Python files.
Create a file called ".env" (copy .env.example) and put your values there.
"""

import os
from pathlib import Path

from dotenv import dotenv_values

# The project root is the folder that contains app.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_db_config():
    """Return the database settings as a dictionary.

    Non-empty process environment values take precedence over .env.
    """
    file_config = dotenv_values(PROJECT_ROOT / ".env")
    return {
        "host": os.getenv("DB_HOST") or file_config.get("DB_HOST") or "localhost",
        "port": int(os.getenv("DB_PORT") or file_config.get("DB_PORT") or "3306"),
        "user": os.getenv("DB_USER") or file_config.get("DB_USER") or "root",
        "password": os.getenv("DB_PASSWORD") or file_config.get("DB_PASSWORD") or "",
        "database": os.getenv("DB_NAME") or file_config.get("DB_NAME") or "water_db",
    }
