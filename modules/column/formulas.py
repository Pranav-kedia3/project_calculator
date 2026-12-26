"""
formulas.py – Pure calculation functions for Column and Lift Wall.

Zone-based: each zone carries its own reinforcement + floor height.
RMC uses total height (not zone sums) because concrete is poured continuously.
No Streamlit imports here.
"""

from common.tmt import get_tmt_weight


# ── Column pure helpers ───────────────────────────────────────────────────────

def column_vertical_bar_length(height_mm: float, bar_diameter_mm: int,
                               lap_multiplier: int) -> float:
    """Length of one vertical bar for a floor segment (mm).
    bar_length = floor_height + lap_multiplier × bar_diameter
    """
    return height_mm + lap_multiplier * bar_diameter_mm


def column_stirrup_length(width_mm: float, breadth_mm: float,
                          cover_mm: float, stirrup_dia_mm: int,
                          stirrup_lap_mult: int) -> float:
    """Cutting length of one stirrup (mm)."""
    inner_w = width_mm - 2 * cover_mm
    inner_b = breadth_mm - 2 * cover_mm
    lap = stirrup_lap_mult * stirrup_dia_mm
    return 2 * inner_w + 2 * inner_b + lap


def column_stirrup_qty(height_mm: float, stirrup_spacing_mm: float) -> int:
    """Number of stirrups for one floor segment."""
    return int(height_mm / stirrup_spacing_mm) + 1


# ── Column BBS (zone-based) ──────────────────────────────────────────────────

def calculate_column_bbs(inp: dict, column_mark: str) -> list[dict]:
    """Return list of BBS row dicts for a column record (zone-based)."""
    width = float(inp["width_mm"])
    breadth = float(inp["breadth_mm"])
    cover = float(inp["clear_cover_mm"])
    stirrup_dia = int(inp["stirrup_diameter_mm"])
    stirrup_sp = float(inp["stirrup_spacing_mm"])
    vert_lap_mult = int(inp.get("vertical_lap_multiplier", 50))
    stirrup_lap_mult = int(inp.get("stirrup_lap_multiplier", 9))
    col_rep = int(inp.get("column_repetition", 1))
    zones = inp.get("zones", [])

    stirrup_cut_len = column_stirrup_length(width, breadth, cover,
                                            stirrup_dia, stirrup_lap_mult)
    stirrup_unit_wt = get_tmt_weight(stirrup_dia)

    bbs_rows = []

    for i, zone in enumerate(zones):
        h = float(zone["floor_height_mm"])
        n_floors = int(zone.get("num_floors", 1))
        zone_name = zone.get("zone_name", "") or f"Zone {i+1}"
        
        # Handle backward compatibility:
        # If 'bar_groups' is not present, fall back to old 'num_bars' and 'bar_diameter_mm'
        if "bar_groups" in zone:
            bar_groups = zone["bar_groups"]
        else:
            bar_groups = [{
                "group_name": "Group 1",
                "num_bars": int(zone.get("num_bars", 4)),
                "diameter_mm": int(zone.get("bar_diameter_mm", 16))
            }]

        for grp in bar_groups:
            n_bars = int(grp.get("num_bars", 1))
            dia = int(grp.get("diameter_mm", 12))
            grp_name = grp.get("group_name", "Group").strip()
            
            unit_wt = get_tmt_weight(dia)
            bar_len = column_vertical_bar_length(h, dia, vert_lap_mult)
            total_qty = n_bars * n_floors * col_rep
            total_len_m = (bar_len / 1000) * total_qty
            
            bbs_rows.append({
                "component": column_mark,
                "bar_type": f"Vertical {grp_name} {n_bars}-T{dia}",
                "zone": zone_name,
                "diameter_mm": dia,
                "cutting_length_mm": round(bar_len, 1),
                "qty_per_floor": n_bars,
                "num_floors": n_floors,
                "column_repetition": col_rep,
                "total_qty": total_qty,
                "total_length_m": round(total_len_m, 3),
                "unit_weight_kg_m": unit_wt,
                "total_weight_kg": round(total_len_m * unit_wt, 3),
            })

        # Stirrups for this zone
        stirrup_qty_seg = column_stirrup_qty(h, stirrup_sp)
        total_stirrup_qty = stirrup_qty_seg * n_floors * col_rep
        total_stirrup_len_m = (stirrup_cut_len / 1000) * total_stirrup_qty
        bbs_rows.append({
            "component": column_mark,
            "bar_type": f"Stirrup T{stirrup_dia}@{stirrup_sp:.0f}",
            "zone": zone_name,
            "diameter_mm": stirrup_dia,
            "cutting_length_mm": round(stirrup_cut_len, 1),
            "qty_per_floor": stirrup_qty_seg,
            "num_floors": n_floors,
            "column_repetition": col_rep,
            "total_qty": total_stirrup_qty,
            "total_length_m": round(total_stirrup_len_m, 3),
            "unit_weight_kg_m": stirrup_unit_wt,
            "total_weight_kg": round(total_stirrup_len_m * stirrup_unit_wt, 3),
        })

    return bbs_rows


def calculate_column_rmc(inp: dict) -> float:
    """Column RMC = W × B × total_building_height × column_repetition.
    Concrete is poured continuously — no zone splits for RMC.
    """
    if not inp.get("rmc_enabled", True):
        return 0.0
    w = float(inp["width_mm"]) / 1000
    b = float(inp["breadth_mm"]) / 1000
    h = float(inp.get("total_building_height_mm", 0)) / 1000
    rep = int(inp.get("column_repetition", 1))
    return round(w * b * h * rep, 4)


# ── Lift Wall pure helpers ────────────────────────────────────────────────────

def lift_vertical_qty(wall_length_mm: float, spacing_mm: float) -> int:
    return int(wall_length_mm / spacing_mm) + 1


def lift_vertical_bar_length(height_mm: float, dia_mm: int,
                             lap_mult: int) -> float:
    return height_mm + lap_mult * dia_mm


def lift_horizontal_qty(height_mm: float, spacing_mm: float) -> int:
    return int(height_mm / spacing_mm) + 1


def lift_horizontal_bar_length(wall_length_mm: float, dia_mm: int,
                               lap_mult: int) -> float:
    return wall_length_mm + lap_mult * dia_mm


# ── Lift Wall BBS (zone-based) ───────────────────────────────────────────────

def calculate_lift_bbs(inp: dict, wall_mark: str) -> list[dict]:
    """Return list of BBS row dicts for a lift wall segment (zone-based)."""
    wall_length = float(inp["wall_length_mm"])
    vert_lap_mult = int(inp.get("vertical_lap_multiplier", 50))
    horiz_lap_mult = int(inp.get("horizontal_lap_multiplier", 9))
    two_face = bool(inp.get("two_face", True))
    face_mult = 2 if two_face else 1
    wall_rep = int(inp.get("wall_repetition", 1))
    zones = inp.get("zones", [])

    bbs_rows = []

    for i, zone in enumerate(zones):
        h = float(zone["floor_height_mm"])
        n_floors = int(zone.get("num_floors", 1))
        zone_name = zone.get("zone_name", "") or f"Zone {i+1}"

        vert_dia = int(zone.get("vertical_diameter_mm", 12))
        vert_sp = float(zone.get("vertical_spacing_mm", 150))
        horiz_dia = int(zone.get("horizontal_diameter_mm", 10))
        horiz_sp = float(zone.get("horizontal_spacing_mm", 200))

        vert_unit_wt = get_tmt_weight(vert_dia)
        horiz_unit_wt = get_tmt_weight(horiz_dia)

        # Vertical bars
        vert_qty_per_face = lift_vertical_qty(wall_length, vert_sp)
        vert_bar_len = lift_vertical_bar_length(h, vert_dia, vert_lap_mult)
        vert_total_qty = vert_qty_per_face * face_mult * n_floors * wall_rep
        vert_total_len_m = (vert_bar_len / 1000) * vert_total_qty
        face_label = " (2-face)" if two_face else ""
        bbs_rows.append({
            "component": wall_mark,
            "bar_type": f"Vertical T{vert_dia}@{vert_sp:.0f}{face_label}",
            "zone": zone_name,
            "diameter_mm": vert_dia,
            "cutting_length_mm": round(vert_bar_len, 1),
            "qty_per_face": vert_qty_per_face,
            "faces": face_mult,
            "num_floors": n_floors,
            "wall_repetition": wall_rep,
            "total_qty": vert_total_qty,
            "total_length_m": round(vert_total_len_m, 3),
            "unit_weight_kg_m": vert_unit_wt,
            "total_weight_kg": round(vert_total_len_m * vert_unit_wt, 3),
        })

        # Horizontal bars
        horiz_qty_per_face = lift_horizontal_qty(h, horiz_sp)
        horiz_bar_len = lift_horizontal_bar_length(wall_length, horiz_dia,
                                                   horiz_lap_mult)
        horiz_total_qty = horiz_qty_per_face * face_mult * n_floors * wall_rep
        horiz_total_len_m = (horiz_bar_len / 1000) * horiz_total_qty
        bbs_rows.append({
            "component": wall_mark,
            "bar_type": f"Horizontal T{horiz_dia}@{horiz_sp:.0f}{face_label}",
            "zone": zone_name,
            "diameter_mm": horiz_dia,
            "cutting_length_mm": round(horiz_bar_len, 1),
            "qty_per_face": horiz_qty_per_face,
            "faces": face_mult,
            "num_floors": n_floors,
            "wall_repetition": wall_rep,
            "total_qty": horiz_total_qty,
            "total_length_m": round(horiz_total_len_m, 3),
            "unit_weight_kg_m": horiz_unit_wt,
            "total_weight_kg": round(horiz_total_len_m * horiz_unit_wt, 3),
        })

    return bbs_rows


def calculate_lift_rmc(inp: dict) -> float:
    """Lift Wall RMC = length × thickness × total_lift_height × wall_repetition.
    Uses total_lift_height_mm (separate from zone heights) because lifts
    typically extend 1-2 floors above the building height.
    """
    if not inp.get("rmc_enabled", True):
        return 0.0
    length = float(inp["wall_length_mm"]) / 1000
    thickness = float(inp["wall_thickness_mm"]) / 1000
    h = float(inp.get("total_lift_height_mm", 0)) / 1000
    rep = int(inp.get("wall_repetition", 1))
    return round(length * thickness * h * rep, 4)
