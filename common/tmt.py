TMT_WEIGHT = {
    6: 0.22,
    8: 0.395,
    10: 0.617,
    12: 0.888,
    16: 1.58,
    20: 2.47,
    25: 3.85,
    32: 6.31,
}

DIAMETER_OPTIONS = list(TMT_WEIGHT.keys())

CONCRETE_GRADE_OPTIONS = ["M15", "M20", "M25", "M30", "M35", "M40", "M45", "M50"]

def get_tmt_weight(diameter_mm: int) -> float:
    """Return the weight of TMT per kg/meter for a given diameter."""
    return TMT_WEIGHT.get(diameter_mm, 0.0)
