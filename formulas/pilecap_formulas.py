import math
import numpy as np

from common.tmt import get_tmt_weight
from geometry.polygon import SHAPELY_AVAILABLE
from geometry.line_intersections import get_horizontal_line_segment, get_vertical_line_segment

if SHAPELY_AVAILABLE:
    from shapely.geometry import LineString

def calculate_unit_weight(diameter_mm: int) -> float:
    return get_tmt_weight(diameter_mm) or (diameter_mm**2) / 162.0

def round_length(length_mm: float, rounding_mm: int) -> float:
    if rounding_mm == 0 or rounding_mm is None:
        return round(length_mm, 2)
    return math.ceil(length_mm / rounding_mm) * rounding_mm

def generate_horizontal_bars(inner_polygon, spacing_mm: float, settings: dict):
    if not SHAPELY_AVAILABLE or inner_polygon is None:
        return []

    minx, miny, maxx, maxy = inner_polygon.bounds
    spacing_span = maxy - miny

    if spacing_span <= 0:
        return []

    qty = int(spacing_span / spacing_mm) + 1
    y_positions = np.linspace(miny, maxy, qty)

    bend = settings.get("u_shape_bend_per_side_mm", 0)
    diameter = settings.get("diameter_mm", 16)

    bars = []
    bar_no = 1

    for y in y_positions:
        start_x, end_x = get_horizontal_line_segment(inner_polygon, y, minx, maxx)
        if start_x == end_x:
            continue
        
        base_length = end_x - start_x
        cutting_length = round(base_length + 2 * bend, 2)
        bars.append({
            "bar_no": bar_no,
            "coord": round(y, 2),
            "start": round(start_x, 2),
            "end": round(end_x, 2),
            "base_length_mm": round(base_length, 2),
            "u_shape_bend_per_side_mm": bend,
            "cutting_length_mm": cutting_length,
            "diameter_mm": diameter,
            "unit_weight_kg_m": calculate_unit_weight(diameter),
            "spacing_mm": spacing_mm
        })
        bar_no += 1

    return bars

def generate_vertical_bars(inner_polygon, spacing_mm: float, settings: dict):
    if not SHAPELY_AVAILABLE or inner_polygon is None:
        return []

    minx, miny, maxx, maxy = inner_polygon.bounds
    spacing_span = maxx - minx

    if spacing_span <= 0:
        return []

    qty = int(spacing_span / spacing_mm) + 1
    x_positions = np.linspace(minx, maxx, qty)

    bend = settings.get("u_shape_bend_per_side_mm", 0)
    diameter = settings.get("diameter_mm", 16)

    bars = []
    bar_no = 1

    for x in x_positions:
        start_y, end_y = get_vertical_line_segment(inner_polygon, x, miny, maxy)
        if start_y == end_y:
            continue
            
        base_length = end_y - start_y
        cutting_length = round(base_length + 2 * bend, 2)
        bars.append({
            "bar_no": bar_no,
            "coord": round(x, 2),
            "start": round(start_y, 2),
            "end": round(end_y, 2),
            "base_length_mm": round(base_length, 2),
            "u_shape_bend_per_side_mm": bend,
            "cutting_length_mm": cutting_length,
            "diameter_mm": diameter,
            "unit_weight_kg_m": calculate_unit_weight(diameter),
            "spacing_mm": spacing_mm
        })
        bar_no += 1

    return bars

def calculate_binder(inner_perimeter_mm: float, depth_mm: float, binder_inputs: dict, repetition_qty: int):
    if not binder_inputs.get("enable", False):
        return None

    diameter = binder_inputs["diameter_mm"]
    spacing = binder_inputs["spacing_mm"]
    lap_mult = binder_inputs.get("lap_multiplier", 50)
    extra = binder_inputs.get("additional_allowance_mm", 0)

    lap = lap_mult * diameter
    length_each_mm = round(inner_perimeter_mm + lap + extra, 2)

    qty_per_cap = int(depth_mm / spacing) + 1
    unit_weight = calculate_unit_weight(diameter)

    total_qty = qty_per_cap * repetition_qty
    total_length_m = total_qty * length_each_mm / 1000
    total_weight_kg = total_length_m * unit_weight

    return {
        "component": "Binder",
        "layer": "Binder",
        "direction": "Around",
        "diameter_mm": diameter,
        "spacing_mm": spacing,
        "qty_per_cap": qty_per_cap,
        "repetition_qty": repetition_qty,
        "total_qty": total_qty,
        "base_length_mm": round(inner_perimeter_mm, 2),
        "extension_each_side_mm": 0,
        "bend_allowance_mm": lap,
        "cutting_length_mm": length_each_mm,
        "total_length_m": round(total_length_m, 3),
        "unit_weight_kg_m": unit_weight,
        "total_weight_kg": round(total_weight_kg, 3),
        "shape_code": "Binder",
        "remarks": f"Lap = {lap_mult}D = {lap}mm",
    }

def calculate_chairs(area_mm2: float, chair_inputs: dict, repetition_qty: int):
    if not chair_inputs.get("enable", False):
        return None

    diameter = chair_inputs["diameter_mm"]
    density = chair_inputs.get("density_per_m2", 1.0)
    height = chair_inputs.get("height_mm", 0)
    top_len = chair_inputs.get("top_length_mm", 300)
    leg_len = chair_inputs.get("leg_length_mm", 300)

    area_m2 = area_mm2 / 1_000_000
    qty_per_cap = math.ceil(area_m2 * density)
    qty_per_cap = max(qty_per_cap, 1)

    length_each_mm = height + top_len + (2 * leg_len)

    unit_weight = calculate_unit_weight(diameter)
    total_qty = qty_per_cap * repetition_qty
    total_length_m = total_qty * length_each_mm / 1000
    total_weight_kg = total_length_m * unit_weight

    return {
        "component": "Chair",
        "layer": "Chair",
        "direction": "Support",
        "diameter_mm": diameter,
        "spacing_mm": 0,
        "qty_per_cap": qty_per_cap,
        "repetition_qty": repetition_qty,
        "total_qty": total_qty,
        "base_length_mm": length_each_mm,
        "cutting_length_mm": length_each_mm,
        "total_length_m": round(total_length_m, 3),
        "unit_weight_kg_m": unit_weight,
        "total_weight_kg": round(total_weight_kg, 3),
        "shape_code": "Chair",
        "remarks": f"H={height}mm, Top={top_len}mm, Leg={leg_len}mm, Area={round(area_m2,2)}m², Density={density}/m²",
    }

def build_bbs_rows_from_bars(bars: list, component: str, layer: str, direction: str, repetition_qty: int):
    rows = []
    for bar in bars:
        diameter = bar["diameter_mm"]
        cutting_length = bar["cutting_length_mm"]
        unit_weight = bar["unit_weight_kg_m"]
        total_length_m = cutting_length / 1000
        total_weight_kg = total_length_m * unit_weight * repetition_qty

        rows.append({
            "component": component,
            "layer": layer,
            "direction": direction,
            "diameter_mm": diameter,
            "spacing_mm": bar.get("spacing_mm", 0),
            "qty_per_cap": 1,
            "repetition_qty": repetition_qty,
            "total_qty": repetition_qty,
            "base_length_mm": bar["base_length_mm"],
            "u_shape_bend_per_side_mm": bar.get("u_shape_bend_per_side_mm", 0),
            "cutting_length_mm": cutting_length,
            "total_length_m": round(total_length_m * repetition_qty, 4),
            "unit_weight_kg_m": unit_weight,
            "total_weight_kg": round(total_weight_kg, 4),
            "shape_code": "Straight",
            "remarks": "",
        })
    return rows

def group_bbs_rows(individual_rows: list, pilecap_mark: str, repetition_qty: int):
    groups = {}
    for row in individual_rows:
        key = (row["component"], row["diameter_mm"], row["cutting_length_mm"])
        if key not in groups:
            groups[key] = row.copy()
            groups[key]["qty_per_cap"] = 0
            groups[key]["total_qty"] = 0
            groups[key]["total_length_m"] = 0.0
            groups[key]["total_weight_kg"] = 0.0
        groups[key]["qty_per_cap"] += 1
        groups[key]["total_qty"] += repetition_qty
        uw = row["unit_weight_kg_m"]
        cl = row["cutting_length_mm"]
        groups[key]["total_length_m"] += round(cl / 1000 * repetition_qty, 4)
        groups[key]["total_weight_kg"] += round(cl / 1000 * repetition_qty * uw, 4)

    grouped = []
    sl = 1
    for key, row in groups.items():
        row["sl_no"] = sl
        row["pilecap_mark"] = pilecap_mark
        row["total_length_m"] = round(row["total_length_m"], 3)
        row["total_weight_kg"] = round(row["total_weight_kg"], 3)
        grouped.append(row)
        sl += 1

    return grouped
