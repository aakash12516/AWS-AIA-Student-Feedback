import os
import re
import pandas as pd
import json
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from config import ALLOWED_EXTENSIONS, FILENAME_REGEX

def is_allowed_extension(filename: str) -> bool:
    """
    Check if the file has an allowed extension (csv or json).
    """
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def matches_naming_convention(filename: str) -> bool:
    return bool(re.match(FILENAME_REGEX, filename))

def basic_csv_sanity_check(path: str, min_rows: int = 1, min_cols: int = 1) -> bool:
    """
    Lightweight check: confirm parseable CSV and not empty.
    """
    try:
        df = pd.read_csv(path, nrows=5)  # read just a few rows quick
    except Exception:
        return False
    return df.shape[0] >= min_rows and df.shape[1] >= min_cols

def basic_json_sanity_check(path: str) -> bool:
    """
    Lightweight check: confirm valid JSON file.
    """
    try:
        with open(path, 'r') as f:
            json.load(f)
        return True
    except Exception:
        return False

def validate_file(path: str, enforce_name: bool = True, check_csv: bool = True) -> tuple[bool, list[str]]:
    """
    Returns (is_valid, messages_list).
    Accepts only CSV or JSON files.
    """
    messages = []
    filename = os.path.basename(path)

    if not os.path.exists(path):
        messages.append("File does not exist.")
        return False, messages

    if not is_allowed_extension(filename):
        messages.append("Extension not allowed; only CSV or JSON.")
        return False, messages

    if enforce_name and not matches_naming_convention(filename):
        messages.append(f"Filename does not match required pattern: {FILENAME_REGEX}")

    if filename.lower().endswith(".csv") and check_csv:
        if not basic_csv_sanity_check(path):
            messages.append("CSV appears invalid or empty.")
    elif filename.lower().endswith(".json"):
        if not basic_json_sanity_check(path):
            messages.append("Invalid JSON format.")

    return (len(messages) == 0), messages
