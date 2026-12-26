from geometry.polygon import Polygon, create_inner_polygon, SHAPELY_AVAILABLE
from formulas.pilecap_formulas import (
    generate_horizontal_bars,
    generate_vertical_bars,
    build_bbs_rows_from_bars,
    group_bbs_rows,
    calculate_binder,
    calculate_chairs
)

def calculate_single_pilecap(inputs: dict) -> dict:
    if not SHAPELY_AVAILABLE:
        raise Exception("Shapely is required for geometric calculations.")
    
    vertices = inputs["vertices"]
    outer_poly = Polygon(vertices)
    side_cover = inputs["covers"]["side"]
    inner_poly, inner_err = create_inner_polygon(outer_poly, side_cover)
    
    if inner_err:
        raise Exception(f"Inner polygon error: {inner_err}")

    rebar_inputs = inputs["reinforcement_inputs"]
    h_bars_bottom, v_bars_bottom = [], []
    h_bars_top, v_bars_top = [], []
    
    if rebar_inputs.get("bottom_x", {}).get("enable"):
        h_bars_bottom = generate_horizontal_bars(inner_poly, rebar_inputs["bottom_x"]["spacing_mm"], rebar_inputs["bottom_x"])
    if rebar_inputs.get("bottom_y", {}).get("enable"):
        v_bars_bottom = generate_vertical_bars(inner_poly, rebar_inputs["bottom_y"]["spacing_mm"], rebar_inputs["bottom_y"])
    if rebar_inputs.get("top_x", {}).get("enable"):
        h_bars_top = generate_horizontal_bars(inner_poly, rebar_inputs["top_x"]["spacing_mm"], rebar_inputs["top_x"])
    if rebar_inputs.get("top_y", {}).get("enable"):
        v_bars_top = generate_vertical_bars(inner_poly, rebar_inputs["top_y"]["spacing_mm"], rebar_inputs["top_y"])
        
    repetition_qty = inputs["repetition_qty"]
    pc_mark = inputs["pilecap_mark"].strip()
    
    all_individual_rows = []
    if h_bars_bottom:
        all_individual_rows += build_bbs_rows_from_bars(h_bars_bottom, "Bottom X", "Bottom", "X", repetition_qty)
    if v_bars_bottom:
        all_individual_rows += build_bbs_rows_from_bars(v_bars_bottom, "Bottom Y", "Bottom", "Y", repetition_qty)
    if h_bars_top:
        all_individual_rows += build_bbs_rows_from_bars(h_bars_top, "Top X", "Top", "X", repetition_qty)
    if v_bars_top:
        all_individual_rows += build_bbs_rows_from_bars(v_bars_top, "Top Y", "Top", "Y", repetition_qty)
        
    grouped_rows = group_bbs_rows(all_individual_rows, pc_mark, repetition_qty)
    
    # Binder
    inner_perimeter_mm = inner_poly.length
    depth_mm = inputs["depth_mm"]
    binder_row = calculate_binder(inner_perimeter_mm, depth_mm, inputs["binder_inputs"], repetition_qty)
    if binder_row:
        binder_row["pilecap_mark"] = pc_mark
        grouped_rows.append(binder_row)

    # Chair
    chair_row = calculate_chairs(outer_poly.area, inputs["chair_inputs"], repetition_qty)
    if chair_row:
        chair_row["pilecap_mark"] = pc_mark
        grouped_rows.append(chair_row)

    # RMC
    total_rmc_m3 = 0.0
    if inputs.get("rmc_inputs", {}).get("enable", False):
        area_m2 = outer_poly.area / 1_000_000
        depth_m = depth_mm / 1000
        total_rmc_m3 = round(area_m2 * depth_m * repetition_qty, 3)

    # Compile record
    pc_record = dict(inputs)
    pc_record.update({
        "area_mm2": outer_poly.area,
        "perimeter_mm": outer_poly.length,
        "inner_perimeter_mm": inner_perimeter_mm,
        "total_rmc_m3": total_rmc_m3,
        "h_bars_bottom": h_bars_bottom,
        "v_bars_bottom": v_bars_bottom,
        "h_bars_top": h_bars_top,
        "v_bars_top": v_bars_top,
        "bbs_rows": grouped_rows,
        "binder_row": binder_row,
        "chair_row": chair_row,
    })
    
    return pc_record

def recalculate_pilecap_from_inputs(pc_record: dict) -> dict:
    """Helper for recalculating an old record during load."""
    return calculate_single_pilecap(pc_record)
