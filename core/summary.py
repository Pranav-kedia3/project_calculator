import pandas as pd

def collect_saved_items(project_data: dict) -> list[dict]:
    """Collect all saved items across all modules into a flat list."""
    items_list = []
    
    # Check old schema: "items": {"pile": [], ...}
    for module_name, module_items in project_data.get("items", {}).items():
        if isinstance(module_items, list):
            for item in module_items:
                i = dict(item)
                i["module"] = module_name
                items_list.append(i)
                
    # Check new schema: "modules": {"beam": {"items": []}, ...}
    for module_name, module_data in project_data.get("modules", {}).items():
        if isinstance(module_data, dict):
            module_items = module_data.get("items", [])
            if isinstance(module_items, list):
                for item in module_items:
                    i = dict(item)
                    i["module"] = module_name
                    items_list.append(i)
                    
    return items_list

def collect_bbs_rows(project_data: dict) -> list[dict]:
    """Collect all BBS rows across all items."""
    rows = []
    items = collect_saved_items(project_data)
    for item in items:
        mod_name = item.get("module", "unknown").replace("_", " ").title()
        mark_key = next((k for k in item.keys() if k.endswith("_mark")), None)
        item_mark = item.get(mark_key, item.get("mark", "Unknown"))
        
        for r in item.get("bbs_rows", []):
            rc = dict(r)
            rc["Module"] = mod_name
            rc["Item Mark"] = item_mark
            rows.append(rc)
    return rows

def build_module_summary(project_data: dict) -> pd.DataFrame:
    """Summarize steel and RMC by module."""
    items = collect_saved_items(project_data)
    if not items:
        return pd.DataFrame()
        
    summary = {}
    for item in items:
        mod = item.get("module", "unknown").replace("_", " ").title()
        if mod not in summary:
            summary[mod] = {"Total Items": 0, "Total Steel (kg)": 0.0, "Total RMC (m³)": 0.0}
            
        summary[mod]["Total Items"] += 1
        
        # Calculate steel (prefer total_steel_kg, fallback to summing bbs_rows)
        steel = item.get("total_steel_kg")
        if steel is None:
            steel = sum(r.get("total_weight_kg", 0) for r in item.get("bbs_rows", []))
        summary[mod]["Total Steel (kg)"] += steel
        
        # Calculate RMC
        summary[mod]["Total RMC (m³)"] += item.get("total_rmc_m3", 0.0)
        
    df = pd.DataFrame([
        {
            "Module": k, 
            "Total Items": v["Total Items"], 
            "Total Steel (kg)": round(v["Total Steel (kg)"], 2), 
            "Total RMC (m³)": round(v["Total RMC (m³)"], 3)
        } 
        for k, v in summary.items()
    ])
    return df

def build_diameter_summary(project_data: dict) -> pd.DataFrame:
    """Summarize steel consumption by diameter."""
    rows = collect_bbs_rows(project_data)
    if not rows:
        return pd.DataFrame()
        
    df = pd.DataFrame(rows)
    if "diameter_mm" not in df.columns or "total_weight_kg" not in df.columns:
        return pd.DataFrame()
        
    dia_sum = df.groupby("diameter_mm")["total_weight_kg"].sum().reset_index()
    dia_sum.columns = ["Diameter (mm)", "Total Weight (kg)"]
    dia_sum["Total Weight (kg)"] = dia_sum["Total Weight (kg)"].round(2)
    return dia_sum

def build_rmc_grade_summary(project_data: dict) -> pd.DataFrame:
    """Summarize RMC volume by concrete grade."""
    items = collect_saved_items(project_data)
    if not items:
        return pd.DataFrame()
        
    summary = {}
    for item in items:
        grade = item.get("concrete_grade") or item.get("inputs", {}).get("concrete_grade") or "Unspecified Grade"
        rmc = item.get("total_rmc_m3", 0.0)
        if rmc > 0:
            summary[grade] = summary.get(grade, 0.0) + rmc
            
    if not summary:
        return pd.DataFrame()
        
    df = pd.DataFrame([
        {"Concrete Grade": k, "Total RMC (m³)": round(v, 3)} 
        for k, v in summary.items()
    ])
    return df

def build_item_breakdown(project_data: dict) -> pd.DataFrame:
    """Provide a flat breakdown of every item in the project."""
    items = collect_saved_items(project_data)
    if not items:
        return pd.DataFrame()
        
    rows = []
    for item in items:
        mod = item.get("module", "unknown").replace("_", " ").title()
        mark_key = next((k for k in item.keys() if k.endswith("_mark")), None)
        item_mark = item.get(mark_key, item.get("mark", "Unknown"))
        
        steel = item.get("total_steel_kg")
        if steel is None:
            steel = sum(r.get("total_weight_kg", 0) for r in item.get("bbs_rows", []))
            
        rows.append({
            "Module": mod,
            "Item Mark": item_mark,
            "Total Steel (kg)": round(steel, 2),
            "Total RMC (m³)": round(item.get("total_rmc_m3", 0.0), 3),
            "Area (sq.ft)": item.get("area_sqft", "N/A"),
            "Concrete Grade": item.get("concrete_grade") or item.get("inputs", {}).get("concrete_grade") or "Unspecified Grade"
        })
        
    return pd.DataFrame(rows)

def build_steel_per_sqft_summary(project_data: dict) -> pd.DataFrame:
    """Summarize steel consumption per square foot."""
    items = collect_saved_items(project_data)
    if not items:
        return pd.DataFrame()
        
    summary = {}
    for item in items:
        area = item.get("area_sqft")
        if area in (None, "N/A") or not isinstance(area, (int, float)):
            continue
        if area <= 0:
            continue
            
        mod = item.get("module", "unknown").replace("_", " ").title()
        if mod not in summary:
            summary[mod] = {"Total Steel (kg)": 0.0, "Total Area (sq.ft)": 0.0}
            
        steel = item.get("total_steel_kg")
        if steel is None:
            steel = sum(r.get("total_weight_kg", 0) for r in item.get("bbs_rows", []))
            
        summary[mod]["Total Steel (kg)"] += steel
        summary[mod]["Total Area (sq.ft)"] += area
        
    if not summary:
        return pd.DataFrame()
        
    rows = []
    for k, v in summary.items():
        steel = v["Total Steel (kg)"]
        area = v["Total Area (sq.ft)"]
        rows.append({
            "Module": k,
            "Total Steel (kg)": round(steel, 2),
            "Total Area (sq.ft)": round(area, 2),
            "Steel (kg/sq.ft)": round(steel / area, 2)
        })
        
    return pd.DataFrame(rows)
