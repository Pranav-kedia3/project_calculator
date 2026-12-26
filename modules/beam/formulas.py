"""
formulas.py – Pure calculation functions for Beam module.
Covers Regular, Plinth, and Tie beams (identical logic).
No Streamlit imports here.
"""

from common.tmt import get_tmt_weight


# ── Pure helpers ──────────────────────────────────────────────────────────────

def main_bar_length(beam_length_mm: float, bar_dia_mm: int,
                    lap_multiplier: int) -> float:
    """Main continuous bar: beam_length + 2 × (lap_mult × dia)."""
    return beam_length_mm + 2 * lap_multiplier * bar_dia_mm


def additional_bar_base_length(
    beam_length_mm: float,
    mode: str,
    percentage: float,
    specified_length_mm: float | None,
    default_percentage: float
) -> float:
    """Returns the base length depending on mode."""
    if mode == "specified" and specified_length_mm is not None:
        return float(specified_length_mm)
    pct = float(percentage) if percentage is not None else default_percentage
    return beam_length_mm * pct


def additional_top_bar_length(base_length: float, bar_dia_mm: int,
                              lap_multiplier: int) -> float:
    """Additional top left/right bar: base_length + lap."""
    return base_length + lap_multiplier * bar_dia_mm


def additional_bottom_mid_length(base_length: float) -> float:
    """Additional bottom middle bar: base_length, no lap."""
    return base_length


def stirrup_cutting_length(width_mm: float, depth_mm: float,
                           cover_mm: float, stirrup_dia_mm: int,
                           stirrup_lap_mult: int) -> float:
    """Stirrup cutting length (same formula as column stirrups)."""
    inner_w = width_mm - 2 * cover_mm
    inner_d = depth_mm - 2 * cover_mm
    lap = stirrup_lap_mult * stirrup_dia_mm
    return 2 * inner_w + 2 * inner_d + lap


def stirrup_span_qty(beam_length_mm: float, spacing_mm: float) -> int:
    """Span (middle 40%) stirrup quantity."""
    span_zone = beam_length_mm * 0.40
    return int(span_zone / spacing_mm) + 1


def stirrup_support_qty(beam_length_mm: float, spacing_mm: float) -> int:
    """Support (left+right 30% each) stirrup quantity. Calculated per side then doubled."""
    support_zone_one_side = beam_length_mm * 0.30
    qty_one_side = int(support_zone_one_side / spacing_mm) + 1
    return qty_one_side * 2


# ── BBS builder ───────────────────────────────────────────────────────────────

def calculate_beam_bbs(inp: dict, beam_mark: str, beam_type: str) -> list[dict]:
    """Return list of BBS row dicts for a beam record."""
    length = float(inp["beam_length_mm"])
    width = float(inp["beam_width_mm"])
    depth = float(inp["beam_depth_mm"])
    cover = float(inp["clear_cover_mm"])
    vert_lap = int(inp.get("vertical_lap_multiplier", 50))
    stirrup_lap = int(inp.get("stirrup_lap_multiplier", 9))
    rep_floor = int(inp.get("repetition_per_floor", 1))
    n_floors = int(inp.get("num_floors", 1))
    total_rep = rep_floor * n_floors

    top_dia = int(inp.get("top_diameter_mm", 16))
    top_n = int(inp.get("top_num_bars", 2))
    bot_dia = int(inp.get("bottom_diameter_mm", 16))
    bot_n = int(inp.get("bottom_num_bars", 3))

    additional_cfg = inp.get("additional_bars", {})
    st_support = inp.get("stirrup_support", {})
    st_span = inp.get("stirrup_span", {})

    bbs = []
    type_label = beam_type.capitalize()

    # ── 1. Main bars (Top and Bottom) ─────────────────────────────────
    if top_n > 0:
        top_len = main_bar_length(length, top_dia, vert_lap)
        top_wt = get_tmt_weight(top_dia)
        total_qty = top_n * total_rep
        total_len_m = (top_len / 1000) * total_qty
        bbs.append({
            "component": beam_mark,
            "beam_type": type_label,
            "bar_type": "Main Top",
            "diameter_mm": top_dia,
            "cutting_length_mm": round(top_len, 1),
            "qty_per_beam": top_n,
            "total_repetition": total_rep,
            "total_qty": total_qty,
            "total_length_m": round(total_len_m, 3),
            "unit_weight_kg_m": top_wt,
            "total_weight_kg": round(total_len_m * top_wt, 3),
        })

    if bot_n > 0:
        bot_len = main_bar_length(length, bot_dia, vert_lap)
        bot_wt = get_tmt_weight(bot_dia)
        total_qty = bot_n * total_rep
        total_len_m = (bot_len / 1000) * total_qty
        bbs.append({
            "component": beam_mark,
            "beam_type": type_label,
            "bar_type": "Main Bottom",
            "diameter_mm": bot_dia,
            "cutting_length_mm": round(bot_len, 1),
            "qty_per_beam": bot_n,
            "total_repetition": total_rep,
            "total_qty": total_qty,
            "total_length_m": round(total_len_m, 3),
            "unit_weight_kg_m": bot_wt,
            "total_weight_kg": round(total_len_m * bot_wt, 3),
        })

    # ── 2. Additional bars ────────────────────────────────────────────
    # Top Left additional
    atl_raw = additional_cfg.get("top_left", [])
    if isinstance(atl_raw, dict):
        atl_list = [atl_raw] if atl_raw.get("enabled", False) else []
    else:
        atl_list = atl_raw
        
    for i, atl in enumerate(atl_list):
        atl_n = int(atl.get("num_bars", 0))
        atl_dia = int(atl.get("diameter_mm", 12))
        grp_name = atl.get("group_name", f"Group {i+1}")
        if atl_n > 0:
            mode = atl.get("length_mode", "default")
            pct = atl.get("percentage")
            spec = atl.get("specified_length_mm")
            
            base_len = additional_bar_base_length(length, mode, pct, spec, 0.30)
            atl_len = additional_top_bar_length(base_len, atl_dia, vert_lap)
            
            atl_wt = get_tmt_weight(atl_dia)
            atl_qty = atl_n * total_rep
            atl_total_m = (atl_len / 1000) * atl_qty
            
            lap_len = vert_lap * atl_dia
            remarks = f"Specified: {spec} mm + lap" if mode == "specified" else f"Default: {pct if pct is not None else 0.30:.2f}L + lap"
            
            bbs.append({
                "component": beam_mark,
                "beam_type": type_label,
                "bar_type": f"Additional Top Left {grp_name}".strip(),
                "diameter_mm": atl_dia,
                "cutting_length_mm": round(atl_len, 1),
                "qty_per_beam": atl_n,
                "total_repetition": total_rep,
                "total_qty": atl_qty,
                "total_length_m": round(atl_total_m, 3),
                "unit_weight_kg_m": atl_wt,
                "total_weight_kg": round(atl_total_m * atl_wt, 3),
                "length_mode": mode,
                "percentage": pct if pct is not None else 0.30,
                "specified_length_mm": spec,
                "base_length_mm": round(base_len, 1),
                "lap_length_mm": lap_len,
                "remarks": remarks
            })

    # Top Right additional
    atr_raw = additional_cfg.get("top_right", [])
    if isinstance(atr_raw, dict):
        atr_list = [atr_raw] if atr_raw.get("enabled", False) else []
    else:
        atr_list = atr_raw

    for i, atr in enumerate(atr_list):
        atr_n = int(atr.get("num_bars", 0))
        atr_dia = int(atr.get("diameter_mm", 12))
        grp_name = atr.get("group_name", f"Group {i+1}")
        if atr_n > 0:
            mode = atr.get("length_mode", "default")
            pct = atr.get("percentage")
            spec = atr.get("specified_length_mm")
            
            base_len = additional_bar_base_length(length, mode, pct, spec, 0.30)
            atr_len = additional_top_bar_length(base_len, atr_dia, vert_lap)
            
            atr_wt = get_tmt_weight(atr_dia)
            atr_qty = atr_n * total_rep
            atr_total_m = (atr_len / 1000) * atr_qty
            
            lap_len = vert_lap * atr_dia
            remarks = f"Specified: {spec} mm + lap" if mode == "specified" else f"Default: {pct if pct is not None else 0.30:.2f}L + lap"
            
            bbs.append({
                "component": beam_mark,
                "beam_type": type_label,
                "bar_type": f"Additional Top Right {grp_name}".strip(),
                "diameter_mm": atr_dia,
                "cutting_length_mm": round(atr_len, 1),
                "qty_per_beam": atr_n,
                "total_repetition": total_rep,
                "total_qty": atr_qty,
                "total_length_m": round(atr_total_m, 3),
                "unit_weight_kg_m": atr_wt,
                "total_weight_kg": round(atr_total_m * atr_wt, 3),
                "length_mode": mode,
                "percentage": pct if pct is not None else 0.30,
                "specified_length_mm": spec,
                "base_length_mm": round(base_len, 1),
                "lap_length_mm": lap_len,
                "remarks": remarks
            })

    # Bottom Middle additional
    abm_raw = additional_cfg.get("bottom_middle", [])
    if isinstance(abm_raw, dict):
        abm_list = [abm_raw] if abm_raw.get("enabled", False) else []
    else:
        abm_list = abm_raw

    for i, abm in enumerate(abm_list):
        abm_n = int(abm.get("num_bars", 0))
        abm_dia = int(abm.get("diameter_mm", 12))
        grp_name = abm.get("group_name", f"Group {i+1}")
        if abm_n > 0:
            mode = abm.get("length_mode", "default")
            pct = abm.get("percentage")
            spec = abm.get("specified_length_mm")
            
            base_len = additional_bar_base_length(length, mode, pct, spec, 0.70)
            abm_len = additional_bottom_mid_length(base_len)
            
            abm_wt = get_tmt_weight(abm_dia)
            abm_qty = abm_n * total_rep
            abm_total_m = (abm_len / 1000) * abm_qty
            
            remarks = f"Specified: {spec} mm" if mode == "specified" else f"Default: {pct if pct is not None else 0.70:.2f}L"
            
            bbs.append({
                "component": beam_mark,
                "beam_type": type_label,
                "bar_type": f"Additional Bottom Mid {grp_name}".strip(),
                "diameter_mm": abm_dia,
                "cutting_length_mm": round(abm_len, 1),
                "qty_per_beam": abm_n,
                "total_repetition": total_rep,
                "total_qty": abm_qty,
                "total_length_m": round(abm_total_m, 3),
                "unit_weight_kg_m": abm_wt,
                "total_weight_kg": round(abm_total_m * abm_wt, 3),
                "length_mode": mode,
                "percentage": pct if pct is not None else 0.70,
                "specified_length_mm": spec,
                "base_length_mm": round(base_len, 1),
                "lap_length_mm": 0,
                "remarks": remarks
            })

    # ── 3. Stirrups ───────────────────────────────────────────────────
    # Support stirrups
    sup_dia = int(st_support.get("diameter_mm", 8))
    sup_sp = float(st_support.get("spacing_mm", 100))
    sup_cut = stirrup_cutting_length(width, depth, cover, sup_dia, stirrup_lap)
    sup_qty_per = stirrup_support_qty(length, sup_sp)
    sup_total_qty = sup_qty_per * total_rep
    sup_wt = get_tmt_weight(sup_dia)
    sup_total_m = (sup_cut / 1000) * sup_total_qty
    bbs.append({
        "component": beam_mark,
        "beam_type": type_label,
        "bar_type": f"Stirrup Support T{sup_dia}@{sup_sp:.0f}",
        "diameter_mm": sup_dia,
        "cutting_length_mm": round(sup_cut, 1),
        "qty_per_beam": sup_qty_per,
        "total_repetition": total_rep,
        "total_qty": sup_total_qty,
        "total_length_m": round(sup_total_m, 3),
        "unit_weight_kg_m": sup_wt,
        "total_weight_kg": round(sup_total_m * sup_wt, 3),
    })

    # Span stirrups
    span_dia = int(st_span.get("diameter_mm", 8))
    span_sp = float(st_span.get("spacing_mm", 150))
    span_cut = stirrup_cutting_length(width, depth, cover, span_dia, stirrup_lap)
    span_qty_per = stirrup_span_qty(length, span_sp)
    span_total_qty = span_qty_per * total_rep
    span_wt = get_tmt_weight(span_dia)
    span_total_m = (span_cut / 1000) * span_total_qty
    bbs.append({
        "component": beam_mark,
        "beam_type": type_label,
        "bar_type": f"Stirrup Span T{span_dia}@{span_sp:.0f}",
        "diameter_mm": span_dia,
        "cutting_length_mm": round(span_cut, 1),
        "qty_per_beam": span_qty_per,
        "total_repetition": total_rep,
        "total_qty": span_total_qty,
        "total_length_m": round(span_total_m, 3),
        "unit_weight_kg_m": span_wt,
        "total_weight_kg": round(span_total_m * span_wt, 3),
    })

    return bbs


def calculate_beam_rmc(inp: dict) -> float:
    """Beam RMC = L × W × D / 1e9 × total_repetition."""
    if not inp.get("rmc_enabled", True):
        return 0.0
    l = float(inp["beam_length_mm"])
    w = float(inp["beam_width_mm"])
    d = float(inp["beam_depth_mm"])
    rep = int(inp.get("repetition_per_floor", 1)) * int(inp.get("num_floors", 1))
    return round((l * w * d / 1_000_000_000) * rep, 4)
