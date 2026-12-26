import pandas as pd

def get_bbs_dataframe(bbs_rows: list) -> pd.DataFrame:
    df = pd.DataFrame(bbs_rows)
    if not df.empty:
        display_cols = [
            c for c in [
                "component", "layer", "direction", "diameter_mm", "spacing_mm",
                "qty_per_cap", "total_qty", "base_length_mm", "cutting_length_mm",
                "total_length_m", "unit_weight_kg_m", "total_weight_kg", "shape_code",
            ]
            if c in df.columns
        ]
        return df[display_cols]
    return df

def get_diameter_summary_dataframe(bbs_rows: list) -> pd.DataFrame:
    df = pd.DataFrame(bbs_rows)
    if not df.empty and "diameter_mm" in df.columns:
        dia_sum = df.groupby("diameter_mm")[["total_length_m", "total_weight_kg"]].sum().reset_index()
        return dia_sum
    return pd.DataFrame()
