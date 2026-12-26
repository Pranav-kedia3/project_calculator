"""
models.py – Default data schemas for Column and Lift Wall items.

Zone-based system: each column/lift is divided into reinforcement zones
that bind floor height + number of floors + reinforcement together.
"""


def get_default_column_zone() -> dict:
    """One reinforcement zone for a column."""
    return {
        "zone_name": "",
        "floor_height_mm": 3000,
        "num_floors": 1,
        "bar_groups": [
            {
                "group_name": "Group 1",
                "num_bars": 4,
                "diameter_mm": 16
            }
        ],
        "remarks": "",
    }


def get_default_lift_zone() -> dict:
    """One reinforcement zone for a lift wall segment."""
    return {
        "zone_name": "",
        "floor_height_mm": 3000,
        "num_floors": 1,
        "vertical_diameter_mm": 12,
        "vertical_spacing_mm": 150,
        "horizontal_diameter_mm": 10,
        "horizontal_spacing_mm": 200,
        "remarks": "",
    }


def get_default_column() -> dict:
    return {
        "column_mark": "C-1",
        "inputs": {
            # Geometry
            "width_mm": 300,
            "breadth_mm": 300,
            "clear_cover_mm": 40,
            # Total building height (reference / RMC)
            "total_building_height_mm": 30000,
            # Column repetition
            "column_repetition": 1,
            # Stirrup
            "stirrup_diameter_mm": 8,
            "stirrup_spacing_mm": 150,
            # Lap / hook multipliers
            "vertical_lap_multiplier": 50,
            "stirrup_lap_multiplier": 9,
            # Reinforcement zones
            "zones": [get_default_column_zone()],
            # RMC
            "rmc_enabled": True,
            "concrete_grade": "M30",
        },
    }


def get_default_lift_wall_segment() -> dict:
    return {
        "wall_mark": "LW-1",
        "inputs": {
            "wall_length_mm": 3000,
            "wall_thickness_mm": 200,
            "clear_cover_mm": 40,
            # Total lift height (usually 1-2 floors taller than building)
            "total_lift_height_mm": 36000,
            # Wall repetition
            "wall_repetition": 1,
            # Lap / hook multipliers
            "vertical_lap_multiplier": 50,
            "horizontal_lap_multiplier": 9,
            # Two-face toggle
            "two_face": True,
            # Reinforcement zones (each zone can have different vert/horiz)
            "zones": [get_default_lift_zone()],
            # RMC
            "rmc_enabled": True,
            "concrete_grade": "M30",
        },
    }
