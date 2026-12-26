import io
import pandas as pd
from datetime import date
from common.formatting import safe_sheet_name
from core.summary import (
    build_module_summary,
    build_diameter_summary,
    build_rmc_grade_summary,
    build_item_breakdown,
    build_steel_per_sqft_summary,
    collect_bbs_rows,
    collect_saved_items
)

def _add_module_specific_sheets(writer, module_name: str, items: list):
    """Add module-specific detailed summary sheets if available."""
    if not items:
        return
        
    if module_name == "pile":
        rows = []
        for p in items:
            inp = p.get("inputs", {})
            rows.append({
                "Pile Mark":       p.get("pile_mark", ""),
                "Quantity":        p.get("quantity", 1),
                "Depth (mm)":      inp.get("pile_depth", 0),
                "Diameter (mm)":   inp.get("pile_dia",   0),
                "Total Steel (kg)": round(p.get("total_steel_kg", 0), 2),
                "Total RMC (m³)":   round(p.get("total_rmc_m3",   0), 3),
            })
        pd.DataFrame(rows).to_excel(writer, sheet_name=safe_sheet_name("Pile Summary"), index=False)
        
    elif module_name == "pilecap":
        rows = []
        for pc in items:
            steel = pc.get("total_steel_kg", sum(r.get("total_weight_kg", 0) for r in pc.get("bbs_rows", [])))
            area  = pc.get("area_mm2", 0) / 1e6
            depth = pc.get("depth_mm", 0) / 1000
            if "total_rmc_m3" in pc:
                rmc = pc["total_rmc_m3"]
            else:
                rmc = (area * depth) * pc.get("repetition_qty", 1) if pc.get("rmc_inputs", {}).get("enable", False) else 0.0
            rows.append({
                "Pile Cap Mark":   pc.get("pilecap_mark", ""),
                "Quantity":        pc.get("repetition_qty", 1),
                "Depth (mm)":      pc.get("depth_mm", 0),
                "Area (m²)":       round(area, 3),
                "Total Steel (kg)": round(steel, 2),
                "Total RMC (m³)":   round(rmc,   3),
            })
        pd.DataFrame(rows).to_excel(writer, sheet_name=safe_sheet_name("Pile Cap Summary"), index=False)
        
    elif module_name == "slab":
        rows = []
        for s in items:
            inp = s.get("inputs", {})
            rows.append({
                "Slab Mark":        s.get("slab_mark", ""),
                "Length (mm)":      inp.get("length_mm",  0),
                "Breadth (mm)":     inp.get("breadth_mm", 0),
                "Depth (mm)":       inp.get("depth_mm",   0),
                "Rep/Floor":        inp.get("repetition_per_floor", 1),
                "Floor Multiplier": inp.get("floor_multiplier",     1),
                "Total Repetition": s.get("total_repetition", 1),
                "Area (m²)":        round(s.get("area_m2", 0), 4),
                "Total Steel (kg)": round(s.get("total_steel_kg", 0), 2),
                "Total RMC (m³)":   round(s.get("total_rmc_m3",   0), 4),
            })
        pd.DataFrame(rows).to_excel(writer, sheet_name=safe_sheet_name("Slab Summary"), index=False)
        
    elif module_name == "column":
        rows = []
        for c in items:
            inp = c.get("inputs", {})
            zones = inp.get("zones", [])
            rows.append({
                "Column Mark":       c.get("column_mark", ""),
                "Width (mm)":        inp.get("width_mm", 0),
                "Breadth (mm)":      inp.get("breadth_mm", 0),
                "Cover (mm)":        inp.get("clear_cover_mm", 0),
                "Building Ht (mm)":  inp.get("total_building_height_mm", 0),
                "Repetition":        inp.get("column_repetition", 1),
                "Stirrup Dia":       inp.get("stirrup_diameter_mm", 0),
                "Stirrup Sp (mm)":   inp.get("stirrup_spacing_mm", 0),
                "Zones":             len(zones),
                "Total Steel (kg)":  round(c.get("total_steel_kg", 0), 2),
                "Total RMC (m³)":    round(c.get("total_rmc_m3",   0), 3),
            })
        pd.DataFrame(rows).to_excel(writer, sheet_name=safe_sheet_name("Column Summary"), index=False)
        
    elif module_name == "lift_wall":
        rows = []
        for lw in items:
            inp = lw.get("inputs", {})
            zones = inp.get("zones", [])
            rows.append({
                "Wall Mark":         lw.get("wall_mark", ""),
                "Length (mm)":       inp.get("wall_length_mm",   0),
                "Thickness (mm)":    inp.get("wall_thickness_mm", 0),
                "Cover (mm)":        inp.get("clear_cover_mm",   0),
                "Lift Height (mm)":  inp.get("total_lift_height_mm", 0),
                "Repetition":        inp.get("wall_repetition", 1),
                "Two Face":          inp.get("two_face", True),
                "Zones":             len(zones),
                "Total Steel (kg)":  round(lw.get("total_steel_kg", 0), 2),
                "Total RMC (m³)":    round(lw.get("total_rmc_m3",   0), 3),
            })
        pd.DataFrame(rows).to_excel(writer, sheet_name=safe_sheet_name("Lift Wall Summary"), index=False)
        
    elif module_name == "beam":
        rows = []
        for b in items:
            inp = b.get("inputs", {})
            rows.append({
                "Beam Mark":         b.get("beam_mark", ""),
                "Beam Type":         b.get("beam_type", "regular").capitalize(),
                "Length (mm)":       inp.get("beam_length_mm", 0),
                "Width (mm)":        inp.get("beam_width_mm", 0),
                "Depth (mm)":        inp.get("beam_depth_mm", 0),
                "Top Dia (mm)":      inp.get("top_diameter_mm", 0),
                "Bot Dia (mm)":      inp.get("bottom_diameter_mm", 0),
                "Rep/Floor":         inp.get("repetition_per_floor", 1),
                "Floors":            inp.get("num_floors", 1),
                "Total Rep":         b.get("total_repetition", 1),
                "Total Steel (kg)":  round(b.get("total_steel_kg", 0), 2),
                "Total RMC (m³)":    round(b.get("total_rmc_m3",   0), 3),
            })
        pd.DataFrame(rows).to_excel(writer, sheet_name=safe_sheet_name("Beam Summary"), index=False)

def create_module_excel_export(module_name: str, module_items: list, project_info: dict) -> bytes:
    """Exports only one module's saved items and detailed breakdown."""
    output = io.BytesIO()
    
    # Simulate a project_data struct containing only this module
    simulated_project = {
        "project_info": project_info,
        "items": {module_name: module_items}
    }
    
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        
        # Module Summary
        mod_summary_df = build_module_summary(simulated_project)
        if not mod_summary_df.empty:
            mod_summary_df.to_excel(writer, sheet_name=safe_sheet_name(f"{module_name.title()} Summary Overview"), index=False)
            
        # Specific breakdown summary
        _add_module_specific_sheets(writer, module_name, module_items)
            
        # BBS
        bbs_rows = collect_bbs_rows(simulated_project)
        if bbs_rows:
            bbs_df = pd.DataFrame(bbs_rows)
            bbs_df.to_excel(writer, sheet_name=safe_sheet_name(f"{module_name.title()} BBS"), index=False)
            
        # Diameter wise
        dia_df = build_diameter_summary(simulated_project)
        if not dia_df.empty:
            dia_df.to_excel(writer, sheet_name=safe_sheet_name("Diameter Wise TMT"), index=False)
            
        # RMC Grade wise
        rmc_df = build_rmc_grade_summary(simulated_project)
        if not rmc_df.empty:
            rmc_df.to_excel(writer, sheet_name=safe_sheet_name("RMC Grade Wise"), index=False)
            
    output.seek(0)
    return output.read()

def create_project_excel_export(project_data: dict) -> bytes:
    """Exports the full project report from the Summary tab."""
    project_info = project_data.get("project_info", {})
    if not project_info:
        project_info = {
            "project_name": project_data.get("project_name", "Project"),
            "client": project_data.get("client", ""),
            "prepared_by": project_data.get("prepared_by", ""),
            "date": project_data.get("date", str(date.today())),
        }
    wastage_pct = project_data.get("project_settings", {}).get("wastage_percent", 5.0)
    
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        
        # 1. Project Summary
        mod_sum_df = build_module_summary(project_data)
        grand_total_steel = mod_sum_df["Total Steel (kg)"].sum() if not mod_sum_df.empty else 0
        grand_total_rmc = mod_sum_df["Total RMC (m³)"].sum() if not mod_sum_df.empty else 0
        
        summary_df = pd.DataFrame([
            {"Metric": "Project Name",               "Value": project_info.get("project_name", "")},
            {"Metric": "Client",                     "Value": project_info.get("client", "")},
            {"Metric": "Prepared By",                "Value": project_info.get("prepared_by", "")},
            {"Metric": "Date",                       "Value": str(project_info.get("date", ""))},
            {"Metric": "Wastage Setting (%)",        "Value": wastage_pct},
            {"Metric": "Grand Total Steel (kg) [No Wastage]", "Value": round(grand_total_steel, 2)},
            {"Metric": f"Grand Total Steel (kg) [With {wastage_pct}% Wastage]", "Value": round(grand_total_steel * (1 + wastage_pct / 100), 2)},
            {"Metric": "Grand Total RMC (m³)",       "Value": round(grand_total_rmc,     3)},
        ])
        summary_df.to_excel(writer, sheet_name=safe_sheet_name("Project Summary"), index=False)
        
        # 2. Module Summary
        if not mod_sum_df.empty:
            mod_sum_df.to_excel(writer, sheet_name=safe_sheet_name("Module Summary"), index=False)
            
        # 3. Diameter Wise TMT
        dia_df = build_diameter_summary(project_data)
        if not dia_df.empty:
            dia_df.to_excel(writer, sheet_name=safe_sheet_name("Diameter Wise TMT"), index=False)
            
        # 4. RMC Grade Wise
        rmc_df = build_rmc_grade_summary(project_data)
        if not rmc_df.empty:
            rmc_df.to_excel(writer, sheet_name=safe_sheet_name("RMC Grade Wise"), index=False)
            
        # 5. Steel Per Sqft
        sqft_df = build_steel_per_sqft_summary(project_data)
        if not sqft_df.empty:
            sqft_df.to_excel(writer, sheet_name=safe_sheet_name("Steel Per Sqft"), index=False)
            
        # 6. Item Breakdown
        item_df = build_item_breakdown(project_data)
        if not item_df.empty:
            item_df.to_excel(writer, sheet_name=safe_sheet_name("Item Breakdown"), index=False)
            
        # 7. Full BBS
        bbs_rows = collect_bbs_rows(project_data)
        if bbs_rows:
            bbs_df = pd.DataFrame(bbs_rows)
            # Make sure Module and Item Mark are first
            cols = list(bbs_df.columns)
            for lead in ("Item Mark", "Module"):
                if lead in cols:
                    cols.remove(lead)
            cols = ["Module", "Item Mark"] + cols
            bbs_df = bbs_df[[c for c in cols if c in bbs_df.columns]]
            bbs_df.to_excel(writer, sheet_name=safe_sheet_name("Full Project BBS"), index=False)
            
        # 8. Individual Module Sheets (for backward compatibility)
        items = project_data.get("items", {})
        for mod, mod_items in items.items():
            _add_module_specific_sheets(writer, mod, mod_items)
            
    output.seek(0)
    return output.read()
