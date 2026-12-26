import re
import math

def safe_filename(name: str) -> str:
    """Return a safe filename by replacing non-alphanumeric characters with underscores."""
    if not name:
        return "Untitled"
    return re.sub(r'[^a-zA-Z0-9_\-]', '_', name)

def safe_sheet_name(name: str, fallback: str = "Sheet") -> str:
    """
    Excel sheet names must be <= 31 chars and cannot contain certain characters.
    """
    if not name:
        return fallback
    s_name = re.sub(r'[\\*?:/\[\]]', '_', name)
    return s_name[:31]

def safe_round(value: float, decimal_places: int = 3) -> float:
    """Safe rounding that handles None or NaN."""
    if value is None or math.isnan(value):
        return 0.0
    return round(value, decimal_places)
