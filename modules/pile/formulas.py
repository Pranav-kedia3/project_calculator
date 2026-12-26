import math
from common.tmt import get_tmt_weight

def calculate_pile_rmc(pile_dia_mm: float, pile_depth_mm: float) -> float:
    """Returns RMC per pile in cubic meters (M.T.)."""
    pile_radius = pile_dia_mm / 2 / 1000
    return round(math.pi * pile_radius * pile_radius * pile_depth_mm / 1000, 2)

def calculate_vertical_tmt(pile_depth_mm: float, pile_dia_mm: float, pile_buffer_mm: float, 
                           vertical_thk: int, overlap: int) -> tuple[float, float, float]:
    """Returns (len_of_tmt_m, running_m_total, vertical_tmt_kg) for 1 pile."""
    rebar_area = pile_dia_mm - (pile_buffer_mm * 2)
    vertical_end = rebar_area / 2
    overlap_cal = overlap * vertical_thk
    len_of_tmt = (pile_depth_mm + vertical_end + overlap_cal) / 1000
    return len_of_tmt, overlap_cal, rebar_area

def calculate_stiffener(pile_depth_mm: float, rebar_area: float, stiffener_cc: float, 
                        vertical_thk: int, stiffener_thk: int) -> tuple[int, float]:
    """Returns (stiffener_qty, stiffener_len_m)."""
    stiffener_qty = round((pile_depth_mm / stiffener_cc) + 1, 2)
    stiffener_radius = (rebar_area - (vertical_thk * 2)) / 2
    stiffener_len = round((((2 * math.pi * stiffener_radius) + (2 * 9 * stiffener_thk)) / 1000), 3)
    return stiffener_qty, stiffener_len

def calculate_ring1(in_ring_1_hgt_mm: float, in_ring_1_cc_mm: float, rebar_area: float, 
                    in_ring_1_thk: int) -> tuple[int, float]:
    """Returns (in_ring_1_qty, in_ring_1_len_m)."""
    in_ring_1_qty = round(in_ring_1_hgt_mm / in_ring_1_cc_mm) + 1
    in_ring_1_radius = (rebar_area + (in_ring_1_thk * 2)) / 2
    in_ring_1_len = round((((2 * math.pi * in_ring_1_radius) + (2 * 9 * in_ring_1_thk)) / 1000), 2)
    return in_ring_1_qty, in_ring_1_len

def calculate_ring2(pile_depth_mm: float, in_ring_1_hgt_mm: float, in_ring_2_cc_mm: float, 
                    rebar_area: float, in_ring_2_thk: int) -> tuple[int, float]:
    """Returns (in_ring_2_qty, in_ring_2_len_m)."""
    if pile_depth_mm <= in_ring_1_hgt_mm or in_ring_2_cc_mm <= 0:
        return 0, 0.0
    
    in_ring_2_hgt = pile_depth_mm - in_ring_1_hgt_mm
    in_ring_2_qty = round(in_ring_2_hgt / in_ring_2_cc_mm)
    in_ring_2_radius = (rebar_area + (in_ring_2_thk * 2)) / 2
    in_ring_2_len = round((((2 * math.pi * in_ring_2_radius) + (2 * 9 * in_ring_2_thk)) / 1000), 2)
    return in_ring_2_qty, in_ring_2_len
