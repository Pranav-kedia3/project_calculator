"""
calculator.py – Orchestration for Beam module.
Calls formulas.py, assembles enriched records for session/JSON storage.
"""

from modules.beam.formulas import calculate_beam_bbs, calculate_beam_rmc


def calculate_beam_item(record: dict) -> dict:
    """
    Given a beam record {beam_mark, beam_type, inputs},
    compute BBS rows and totals. Returns enriched record.
    """
    inp = record["inputs"]
    mark = record.get("beam_mark", "B-?")
    beam_type = record.get("beam_type", "regular")

    bbs_rows = calculate_beam_bbs(inp, mark, beam_type)
    total_steel_kg = round(sum(r["total_weight_kg"] for r in bbs_rows), 3)
    total_rmc = calculate_beam_rmc(inp)

    total_rep = int(inp.get("repetition_per_floor", 1)) * int(inp.get("num_floors", 1))

    result = dict(record)
    result.update({
        "bbs_rows": bbs_rows,
        "total_steel_kg": total_steel_kg,
        "total_rmc_m3": total_rmc,
        "total_repetition": total_rep,
        "concrete_grade": inp.get("concrete_grade") or record.get("concrete_grade") or "",
    })
    return result
