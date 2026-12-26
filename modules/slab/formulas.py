"""
formulas.py – Pure calculation functions for the Slab module.

Rules strictly followed:
  - Bar length direction and bar quantity spacing direction are kept separate.
  - Long-span bars: length = slab length; qty = int(breadth / spacing) + 1
  - Short-span bars: length = slab breadth; qty = int(length / spacing) + 1
  - No formulas are mixed into UI code.
"""

import math
from common.tmt import get_tmt_weight


# ── Bar dimension helpers ────────────────────────────────────────────────────

def bar_length(
    dimension_mm: float,
    cover_mm: float,
    use_full_dimension: bool,
) -> float:
    """
    Effective bar length (mm).
    If use_full_dimension is True  → dimension_mm
    If use_full_dimension is False → dimension_mm - 2 × cover_mm
    """
    if use_full_dimension:
        return dimension_mm
    return max(dimension_mm - 2 * cover_mm, 0.0)


def qty_along(span_mm: float, spacing_mm: float) -> int:
    """
    Number of bars across a given span at given spacing.
    Formula: int(span / spacing) + 1
    """
    if spacing_mm <= 0:
        return 0
    return int(span_mm / spacing_mm) + 1


# ── Straight/curtailed split ─────────────────────────────────────────────────

def split_straight_curtailed(total_qty: int) -> tuple[int, int]:
    """
    Office rule: split total bars between straight and curtailed.
    If odd → straight = ceil(total/2), curtailed = floor(total/2)
    """
    straight = math.ceil(total_qty / 2)
    curtailed = math.floor(total_qty / 2)
    return straight, curtailed


def curtailed_length(straight_length_mm: float, leave_length_mm: float) -> float:
    """
    Curtailed bar length = straight length - 2 × leave length.
    Returns 0 if result would be negative (invalid geometry).
    """
    return max(straight_length_mm - 2 * leave_length_mm, 0.0)


# ── BBS row builder for one rebar group ─────────────────────────────────────

def calculate_rebar_group(
    group_inputs: dict,
    bar_len_mm: float,      # effective straight bar length
    total_qty_per_slab: int,
    total_repetition: int,
    component_label: str,   # e.g. "Bottom Long Span"
    item_mark: str,
) -> list[dict]:
    """
    Build BBS rows for one rebar group (straight + optional curtailed).
    Returns a list of row dicts (1 or 2 rows).
    """
    if not group_inputs.get("enabled", False):
        return []

    rows = []
    diameter = group_inputs["diameter_mm"]
    unit_weight = get_tmt_weight(diameter) or (diameter ** 2) / 162.0

    if group_inputs.get("curtailed", False):
        leave = group_inputs.get("leave_length_mm", 500)
        curt_len_mm = curtailed_length(bar_len_mm, leave)
        curt_dia = group_inputs.get("curtailed_diameter_mm", diameter)
        curt_uw = get_tmt_weight(curt_dia) or (curt_dia ** 2) / 162.0

        straight_qty_per_slab, curt_qty_per_slab = split_straight_curtailed(total_qty_per_slab)

        # Straight bars
        straight_total_qty = straight_qty_per_slab * total_repetition
        straight_total_len_m = straight_total_qty * bar_len_mm / 1000
        rows.append({
            "slab_mark": item_mark,
            "component": component_label,
            "bar_type": "Straight",
            "diameter_mm": diameter,
            "spacing_mm": group_inputs["spacing_mm"],
            "qty_per_slab": straight_qty_per_slab,
            "total_repetition": total_repetition,
            "total_qty": straight_total_qty,
            "cutting_length_mm": round(bar_len_mm, 2),
            "total_length_m": round(straight_total_len_m, 3),
            "unit_weight_kg_m": unit_weight,
            "total_weight_kg": round(straight_total_len_m * unit_weight, 3),
        })

        # Curtailed bars (only if valid length)
        if curt_len_mm > 0 and curt_qty_per_slab > 0:
            curt_total_qty = curt_qty_per_slab * total_repetition
            curt_total_len_m = curt_total_qty * curt_len_mm / 1000
            rows.append({
                "slab_mark": item_mark,
                "component": component_label,
                "bar_type": "Curtailed",
                "diameter_mm": curt_dia,
                "spacing_mm": group_inputs["spacing_mm"],
                "qty_per_slab": curt_qty_per_slab,
                "total_repetition": total_repetition,
                "total_qty": curt_total_qty,
                "cutting_length_mm": round(curt_len_mm, 2),
                "total_length_m": round(curt_total_len_m, 3),
                "unit_weight_kg_m": curt_uw,
                "total_weight_kg": round(curt_total_len_m * curt_uw, 3),
            })
    else:
        # All straight bars
        total_qty = total_qty_per_slab * total_repetition
        total_len_m = total_qty * bar_len_mm / 1000
        rows.append({
            "slab_mark": item_mark,
            "component": component_label,
            "bar_type": "Straight",
            "diameter_mm": diameter,
            "spacing_mm": group_inputs["spacing_mm"],
            "qty_per_slab": total_qty_per_slab,
            "total_repetition": total_repetition,
            "total_qty": total_qty,
            "cutting_length_mm": round(bar_len_mm, 2),
            "total_length_m": round(total_len_m, 3),
            "unit_weight_kg_m": unit_weight,
            "total_weight_kg": round(total_len_m * unit_weight, 3),
        })

    return rows


# ── Chair ────────────────────────────────────────────────────────────────────

def calculate_chair(
    area_m2: float,
    depth_mm: float,
    chair_inputs: dict,
    total_repetition: int,
    item_mark: str,
) -> dict | None:
    """
    Chair BBS row.
    chair_qty per slab = ceil(area_m2 × density)
    chair_length = depth + 2×leg_length + top_length
    """
    if not chair_inputs.get("enabled", False):
        return None

    diameter = chair_inputs["diameter_mm"]
    density = chair_inputs.get("density_per_m2", 1.0)
    leg = chair_inputs.get("leg_length_mm", 50)
    top = chair_inputs.get("top_length_mm", 100)

    qty_per_slab = math.ceil(area_m2 * density)
    qty_per_slab = max(qty_per_slab, 1)
    total_qty = qty_per_slab * total_repetition

    length_mm = depth_mm + 2 * leg + top
    unit_weight = get_tmt_weight(diameter) or (diameter ** 2) / 162.0
    total_len_m = total_qty * length_mm / 1000

    return {
        "slab_mark": item_mark,
        "component": "Chair",
        "bar_type": "Chair",
        "diameter_mm": diameter,
        "spacing_mm": 0,
        "qty_per_slab": qty_per_slab,
        "total_repetition": total_repetition,
        "total_qty": total_qty,
        "cutting_length_mm": round(length_mm, 2),
        "total_length_m": round(total_len_m, 3),
        "unit_weight_kg_m": unit_weight,
        "total_weight_kg": round(total_len_m * unit_weight, 3),
        "remarks": f"H={depth_mm}mm, Leg={leg}mm, Top={top}mm, {density}/m², Area={round(area_m2, 2)}m²",
    }


# ── RMC ──────────────────────────────────────────────────────────────────────

def calculate_rmc(
    length_mm: float,
    breadth_mm: float,
    depth_mm: float,
    total_repetition: int,
) -> float:
    """
    Total RMC in m³.
    rmc_per_slab (m³) = length × breadth × depth  [all converted from mm to m]
    total_rmc = rmc_per_slab × total_repetition
    """
    rmc_per_slab = (length_mm / 1000) * (breadth_mm / 1000) * (depth_mm / 1000)
    return round(rmc_per_slab * total_repetition, 4)
