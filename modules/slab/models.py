"""
models.py – Slab module default schema.

A slab record stores both the raw inputs and the computed outputs.
The 'inputs' sub-dict is persisted in the project JSON; computed fields
are re-derived on load via calculator.calculate_slab_item().
"""

from common.tmt import DIAMETER_OPTIONS


# ── Default rebar group ──────────────────────────────────────────────────────

def _default_rebar_group(
    enabled: bool = True,
    diameter_mm: int = 10,
    spacing_mm: int = 150,
) -> dict:
    return {
        "enabled": enabled,
        "diameter_mm": diameter_mm,
        "spacing_mm": spacing_mm,
        "curtailed": False,
        "leave_length_mm": 500,
        "curtailed_diameter_mm": diameter_mm,  # defaults to same as straight bar
    }


# ── Default slab ─────────────────────────────────────────────────────────────

def get_default_slab() -> dict:
    return {
        "slab_mark": "S-1",
        "inputs": {
            # Geometry
            "length_mm": 5000.0,
            "breadth_mm": 4000.0,
            "depth_mm": 150.0,
            # Cover
            "clear_cover_mm": 25.0,
            "use_full_dimension": True,   # if False: bar length = dim - 2×cover
            # Repetition
            "repetition_per_floor": 1,
            "floor_multiplier": 1,
            # Reinforcement categories
            "bottom_long": _default_rebar_group(True,  10, 150),
            "bottom_short": _default_rebar_group(True,  10, 150),
            "top_long":    _default_rebar_group(True, 10, 150),
            "top_short":   _default_rebar_group(True, 10, 150),
            # Chair
            "chair_enabled": True,
            "chair_diameter_mm": 8,
            "chair_density_per_m2": 1.0,
            "chair_leg_length_mm": 50,
            "chair_top_length_mm": 100,
            # RMC
            "rmc_enabled": True,
            "concrete_grade": "M30",
        },
    }
