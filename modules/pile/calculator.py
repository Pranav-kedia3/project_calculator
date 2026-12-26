from common.tmt import get_tmt_weight
from modules.pile.formulas import (
    calculate_pile_rmc,
    calculate_vertical_tmt,
    calculate_stiffener,
    calculate_ring1,
    calculate_ring2
)

def calculate_pile_item(inputs_record: dict) -> dict:
    """Takes a full pile record (with inputs and meta) and orchestrates calculations."""
    # Support both full records {pile_mark, quantity, inputs:{...}} and flat/legacy records
    inputs = inputs_record.get("inputs", None) or inputs_record
    pile = int(
        inputs_record.get("quantity")
        or inputs_record.get("pile_qty")
        or inputs_record.get("repetition_qty")
        or 1
    )
    
    pile_depth = inputs.get("pile_depth", 5000.0)
    pile_dia = inputs.get("pile_dia", 600.0)
    pile_buffer = inputs.get("pile_buffer", 75.0)
    vertical = inputs.get("vertical", 8)
    vertical_thk = inputs.get("vertical_thk", 12)
    overlap = inputs.get("overlap", 40)
    
    stiffener_cc = inputs.get("stiffener_cc", 150.0)
    stiffener_thk = inputs.get("stiffener_thk", 8)
    
    in_ring_1_hgt = inputs.get("in_ring_1_hgt", 2000.0)
    in_ring_1_cc = inputs.get("in_ring_1_cc", 100.0)
    in_ring_1_thk = inputs.get("in_ring_1_thk", 8)
    
    in_ring_2_cc = inputs.get("in_ring_2_cc", 150.0)
    in_ring_2_thk = inputs.get("in_ring_2_thk", 8)

    pile_rmc = calculate_pile_rmc(pile_dia, pile_depth)

    len_of_tmt, overlap_cal, rebar_area = calculate_vertical_tmt(
        pile_depth, pile_dia, pile_buffer, vertical_thk, overlap
    )
    running_m_total = round(len_of_tmt * vertical * pile, 2)
    vertical_tmt_wt = get_tmt_weight(vertical_thk)
    vertical_tmt_kg = round(vertical_tmt_wt * running_m_total, 2)

    stiffener_qty, stiffener_len = calculate_stiffener(
        pile_depth, rebar_area, stiffener_cc, vertical_thk, stiffener_thk
    )
    stiffener_rm_pile = stiffener_len * stiffener_qty
    stiffener_rm_total = round(stiffener_rm_pile * pile, 2)
    stiffener_tmt_wt = get_tmt_weight(stiffener_thk)
    stiffener_tmt_kg = round(stiffener_tmt_wt * stiffener_rm_total, 2)

    in_ring_1_qty, in_ring_1_len = calculate_ring1(
        in_ring_1_hgt, in_ring_1_cc, rebar_area, in_ring_1_thk
    )
    in_ring_1_rm_total = round(in_ring_1_len * in_ring_1_qty * pile, 2)
    in_ring_1_tmt_wt = get_tmt_weight(in_ring_1_thk)
    in_ring_1_tmt_kg = round(in_ring_1_tmt_wt * in_ring_1_rm_total, 2)

    in_ring_2_qty, in_ring_2_len = calculate_ring2(
        pile_depth, in_ring_1_hgt, in_ring_2_cc, rebar_area, in_ring_2_thk
    )
    in_ring_2_rm_total = round(in_ring_2_len * in_ring_2_qty * pile, 2)
    in_ring_2_tmt_wt = get_tmt_weight(in_ring_2_thk)
    in_ring_2_tmt_kg = round(in_ring_2_tmt_wt * in_ring_2_rm_total, 2)

    in_ring_qty_total = in_ring_1_qty + in_ring_2_qty
    total_inner_ring_tmt = in_ring_1_tmt_kg + in_ring_2_tmt_kg
    total_rmc = round(pile_rmc * pile, 3)
    total_pile_rebar = round(vertical_tmt_kg + stiffener_tmt_kg + total_inner_ring_tmt, 2)
    
    bbs_rows = []
    bbs_rows.append({
        "component": "Vertical TMT", "diameter_mm": vertical_thk, "spacing_mm": 0, "qty_per_cap": vertical,
        "repetition_qty": pile, "total_qty": vertical * pile, "base_length_mm": pile_depth + rebar_area/2,
        "cutting_length_mm": round(len_of_tmt * 1000, 2), "total_length_m": running_m_total,
        "unit_weight_kg_m": vertical_tmt_wt, "total_weight_kg": vertical_tmt_kg
    })
    bbs_rows.append({
        "component": "Stiffener", "diameter_mm": stiffener_thk, "spacing_mm": stiffener_cc, "qty_per_cap": stiffener_qty,
        "repetition_qty": pile, "total_qty": stiffener_qty * pile, "base_length_mm": round(stiffener_len * 1000, 2),
        "cutting_length_mm": round(stiffener_len * 1000, 2), "total_length_m": stiffener_rm_total,
        "unit_weight_kg_m": stiffener_tmt_wt, "total_weight_kg": stiffener_tmt_kg
    })
    bbs_rows.append({
        "component": "Ring 1", "diameter_mm": in_ring_1_thk, "spacing_mm": in_ring_1_cc, "qty_per_cap": in_ring_1_qty,
        "repetition_qty": pile, "total_qty": in_ring_1_qty * pile, "base_length_mm": round(in_ring_1_len * 1000, 2),
        "cutting_length_mm": round(in_ring_1_len * 1000, 2), "total_length_m": in_ring_1_rm_total,
        "unit_weight_kg_m": in_ring_1_tmt_wt, "total_weight_kg": in_ring_1_tmt_kg
    })
    if in_ring_2_qty > 0:
        bbs_rows.append({
            "component": "Ring 2", "diameter_mm": in_ring_2_thk, "spacing_mm": in_ring_2_cc, "qty_per_cap": in_ring_2_qty,
            "repetition_qty": pile, "total_qty": in_ring_2_qty * pile, "base_length_mm": round(in_ring_2_len * 1000, 2),
            "cutting_length_mm": round(in_ring_2_len * 1000, 2), "total_length_m": in_ring_2_rm_total,
            "unit_weight_kg_m": in_ring_2_tmt_wt, "total_weight_kg": in_ring_2_tmt_kg
        })

    result = dict(inputs_record)
    # Always normalise top-level identity fields so they survive save/load round-trips
    result["pile_mark"] = (
        inputs_record.get("pile_mark")
        or inputs_record.get("mark")
        or inputs_record.get("pile_name")
        or "Pile-?"
    )
    result["quantity"] = pile
    result["concrete_grade"] = inputs.get("concrete_grade") or inputs_record.get("concrete_grade") or ""
    result.update({
        "calculated": {
            "pile_rmc": pile_rmc,
            "total_rmc": total_rmc,
            "total_pile_rebar": total_pile_rebar,
            "in_ring_qty_total": in_ring_qty_total,
            "overlap_cal": overlap_cal,
            "len_of_tmt": len_of_tmt,
            "running_m_total": running_m_total,
            "vertical_tmt_kg": vertical_tmt_kg,
            "stiffener_radius": (rebar_area - (vertical_thk * 2)) / 2,
            "stiffener_len": stiffener_len,
            "stiffener_qty": stiffener_qty,
            "stiffener_rm_total": stiffener_rm_total,
            "stiffener_tmt_kg": stiffener_tmt_kg,
            "in_ring_1_len": in_ring_1_len,
            "in_ring_1_tmt_kg": in_ring_1_tmt_kg,
            "in_ring_2_rm_total": in_ring_2_rm_total,
            "in_ring_2_tmt_kg": in_ring_2_tmt_kg,
            "total_inner_ring_tmt": total_inner_ring_tmt,
        },
        "total_steel_kg": total_pile_rebar,
        "total_rmc_m3": total_rmc,
        "bbs_rows": bbs_rows
    })

    return result
