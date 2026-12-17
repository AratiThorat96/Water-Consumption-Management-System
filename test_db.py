"""
test_db.py  -  Quick MySQL connection test (README step 10).

Run it from the project folder:

    python test_db.py
"""

from backend.db import check_connection


def main():
    ok, message = check_connection()
    if ok:
        print("MySQL Connected Successfully!")
    else:
        print("Connection FAILED:")
        print(message)


if __name__ == "__main__":
    main()
