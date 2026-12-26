def get_default_pilecap():
    return {
        "pilecap_mark": "P1",
        "repetition_qty": 1,
        "depth_mm": 1100,
        "concrete_grade": "M30",
        "steel_grade": "Fe500",
        "remarks": "As per drawing",
        "covers": {
            "bottom": 75,
            "top": 75,
            "side": 75,
        },
        "vertices": [(0, 0), (2000, 0), (2000, 2000), (0, 2000)],
        "reinforcement_inputs": {
            "bottom_x": {"enable": True, "diameter_mm": 20, "spacing_mm": 100, "u_shape_bend_per_side_mm": 0, "label": "Bottom X Bars", "layer": "Bottom", "direction": "X"},
            "bottom_y": {"enable": True, "diameter_mm": 20, "spacing_mm": 100, "u_shape_bend_per_side_mm": 0, "label": "Bottom Y Bars", "layer": "Bottom", "direction": "Y"},
            "top_x": {"enable": True, "diameter_mm": 12, "spacing_mm": 150, "u_shape_bend_per_side_mm": 0, "label": "Top X Bars", "layer": "Top", "direction": "X"},
            "top_y": {"enable": True, "diameter_mm": 12, "spacing_mm": 150, "u_shape_bend_per_side_mm": 0, "label": "Top Y Bars", "layer": "Top", "direction": "Y"},
        },
        "binder_inputs": {
            "enable": True,
            "diameter_mm": 12,
            "spacing_mm": 150,
            "lap_multiplier": 50,
            "additional_allowance_mm": 0,
        },
        "chair_inputs": {
            "enable": True,
            "override_height": False,
            "height_mm": 700,
            "diameter_mm": 12,
            "density_per_m2": 1.0,
            "top_length_mm": 300,
            "leg_length_mm": 300,
        },
        "rmc_inputs": {
            "enable": True
        }
    }
