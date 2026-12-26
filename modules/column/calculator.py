"""
calculator.py – Orchestration for Column and Lift Wall.
Calls formulas.py, assembles enriched records for session/JSON storage.
"""

from modules.column.formulas import (
    calculate_column_bbs,
    calculate_column_rmc,
    calculate_lift_bbs,
    calculate_lift_rmc,
)


def calculate_column_item(record: dict) -> dict:
    """
    Given a column record {column_mark, inputs}, compute BBS rows and totals.
    Returns enriched record.
    """
    inp = record["inputs"]
    mark = record.get("column_mark", "C-?")

    bbs_rows = calculate_column_bbs(inp, mark)
    total_steel_kg = round(sum(r["total_weight_kg"] for r in bbs_rows), 3)
    total_rmc = calculate_column_rmc(inp)

    result = dict(record)
    result.update({
        "bbs_rows": bbs_rows,
        "total_steel_kg": total_steel_kg,
        "total_rmc_m3": total_rmc,
        "concrete_grade": inp.get("concrete_grade") or record.get("concrete_grade") or "",
    })
    return result


def calculate_lift_item(record: dict) -> dict:
    """
    Given a lift wall record {wall_mark, inputs}, compute BBS rows and totals.
    Returns enriched record.
    """
    inp = record["inputs"]
    mark = record.get("wall_mark", "LW-?")

    bbs_rows = calculate_lift_bbs(inp, mark)
    total_steel_kg = round(sum(r["total_weight_kg"] for r in bbs_rows), 3)
    total_rmc = calculate_lift_rmc(inp)

    result = dict(record)
    result.update({
        "bbs_rows": bbs_rows,
        "total_steel_kg": total_steel_kg,
        "total_rmc_m3": total_rmc,
        "concrete_grade": inp.get("concrete_grade") or record.get("concrete_grade") or "",
    })
    return result
