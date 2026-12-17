"""
utils/helpers.py
----------------
Small helper functions for Pandas tables and CSV export.
"""

import pandas as pd


def records_to_dataframe(records):
    """Convert a list of dictionaries (database rows) into a Pandas DataFrame."""
    return pd.DataFrame(records)


def dataframe_to_csv(dataframe):
    """Convert a DataFrame to CSV text (used by the Streamlit download buttons).

    'utf-8-sig' lets Microsoft Excel open the file with correct characters.
    """
    return dataframe.to_csv(index=False).encode("utf-8-sig")
