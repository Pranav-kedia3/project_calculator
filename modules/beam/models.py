"""
models.py – Default data schemas for Beam items.
Beam types: regular, plinth, tie — all share the same calculation logic.
Main bars: Top (shared num + dia) and Bottom (shared num + dia).
Additional bars have independent counts and diameters.
"""


def get_default_beam() -> dict:
    return {
        "beam_mark": "B-1",
        "beam_type": "regular",  # "regular" | "plinth" | "tie"
        "inputs": {
            # Geometry
            "beam_length_mm": 5000,
            "beam_width_mm": 300,
            "beam_depth_mm": 450,
            "clear_cover_mm": 25,
            # Repetition
            "repetition_per_floor": 1,
            "num_floors": 1,
            # Grades (informational)
            "concrete_grade": "M30",
            "steel_grade": "",
            # Lap multipliers
            "vertical_lap_multiplier": 50,
            "stirrup_lap_multiplier": 9,
            # Main bars — Top (common num + dia across Left/Middle/Right)
            "top_num_bars": 2,
            "top_diameter_mm": 16,
            # Main bars — Bottom (common num + dia across Left/Middle/Right)
            "bottom_num_bars": 3,
            "bottom_diameter_mm": 16,
            # 3 additional bar types (optional, independent counts + diameters, repeatable groups)
            "additional_bars": {
                "top_left":      [],
                "top_right":     [],
                "bottom_middle": [],
            },
            # Stirrup zones (independent diameters)
            "stirrup_support": {"diameter_mm": 8, "spacing_mm": 100},
            "stirrup_span":    {"diameter_mm": 8, "spacing_mm": 150},
            # RMC
            "rmc_enabled": True,
        },
    }
