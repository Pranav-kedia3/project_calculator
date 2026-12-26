"""
calculator.py – Orchestration for the Slab module.

Receives raw inputs dict, calls formulas, returns a complete slab record
ready to store in session state / project JSON.
"""

from modules.slab.formulas import (
    bar_length,
    qty_along,
    calculate_rebar_group,
    calculate_chair,
    calculate_rmc,
)


def calculate_slab_item(record: dict) -> dict:
    """
    Given a slab record (with 'slab_mark' and 'inputs' keys), compute
    all BBS rows, chair, RMC, and summary totals.
    Returns the enriched record (inputs preserved + computed fields added).
    """
    inp = record["inputs"]
    slab_mark = record.get("slab_mark", "S-?")

    length_mm = float(inp["length_mm"])
    breadth_mm = float(inp["breadth_mm"])
    depth_mm = float(inp["depth_mm"])
    cover_mm = float(inp["clear_cover_mm"])
    use_full = bool(inp.get("use_full_dimension", True))

    rep_floor = int(inp.get("repetition_per_floor", 1))
    floor_mult = int(inp.get("floor_multiplier", 1))
    total_rep = rep_floor * floor_mult

    area_m2 = (length_mm / 1000) * (breadth_mm / 1000)

    # ── Effective bar lengths ────────────────────────────────────────────────
    # Long-span bars run along the length → bar length = length dimension
    # Short-span bars run along the breadth → bar length = breadth dimension
    long_bar_len = bar_length(length_mm, cover_mm, use_full)
    short_bar_len = bar_length(breadth_mm, cover_mm, use_full)

    # ── Bar quantities per slab ──────────────────────────────────────────────
    # Long-span bars: qty spread across breadth
    # Short-span bars: qty spread across length
    bottom_long_qty = qty_along(breadth_mm, inp["bottom_long"]["spacing_mm"]) if inp["bottom_long"]["enabled"] else 0
    bottom_short_qty = qty_along(length_mm, inp["bottom_short"]["spacing_mm"]) if inp["bottom_short"]["enabled"] else 0
    top_long_qty = qty_along(breadth_mm, inp["top_long"]["spacing_mm"]) if inp["top_long"]["enabled"] else 0
    top_short_qty = qty_along(length_mm, inp["top_short"]["spacing_mm"]) if inp["top_short"]["enabled"] else 0

    # ── BBS rows ─────────────────────────────────────────────────────────────
    bbs_rows = []

    bbs_rows += calculate_rebar_group(
        inp["bottom_long"], long_bar_len, bottom_long_qty, total_rep,
        "Bottom Long Span", slab_mark,
    )
    bbs_rows += calculate_rebar_group(
        inp["bottom_short"], short_bar_len, bottom_short_qty, total_rep,
        "Bottom Short Span", slab_mark,
    )
    bbs_rows += calculate_rebar_group(
        inp["top_long"], long_bar_len, top_long_qty, total_rep,
        "Top Long Span", slab_mark,
    )
    bbs_rows += calculate_rebar_group(
        inp["top_short"], short_bar_len, top_short_qty, total_rep,
        "Top Short Span", slab_mark,
    )

    # ── Chair ────────────────────────────────────────────────────────────────
    chair_inputs = {
        "enabled":       inp.get("chair_enabled", False),
        "diameter_mm":   inp.get("chair_diameter_mm", 8),
        "density_per_m2": inp.get("chair_density_per_m2", 1.0),
        "leg_length_mm": inp.get("chair_leg_length_mm", 50),
        "top_length_mm": inp.get("chair_top_length_mm", 100),
    }
    chair_row = calculate_chair(area_m2, depth_mm, chair_inputs, total_rep, slab_mark)
    if chair_row:
        bbs_rows.append(chair_row)

    # ── RMC ──────────────────────────────────────────────────────────────────
    total_rmc = 0.0
    if inp.get("rmc_enabled", False):
        total_rmc = calculate_rmc(length_mm, breadth_mm, depth_mm, total_rep)

    # ── Totals ───────────────────────────────────────────────────────────────
    total_steel_kg = round(sum(r["total_weight_kg"] for r in bbs_rows), 3)

    # ── Assemble record ──────────────────────────────────────────────────────
    result = dict(record)          # preserve slab_mark and inputs
    result.update({
        "area_m2": round(area_m2, 4),
        "long_bar_len_mm": round(long_bar_len, 2),
        "short_bar_len_mm": round(short_bar_len, 2),
        "total_repetition": total_rep,
        "bbs_rows": bbs_rows,
        "chair_row": chair_row,
        "total_steel_kg": total_steel_kg,
        "total_rmc_m3": total_rmc,
        "concrete_grade": inp.get("concrete_grade") or record.get("concrete_grade") or "",
    })
    return result
