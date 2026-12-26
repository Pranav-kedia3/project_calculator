"""
ui.py – Streamlit UI for the Columns parent module (zone-based).
Contains:
  - Column Calculator section (toggleable)
  - Lift Wall Calculator section (toggleable)
CSS/theming: inherited from app.py. No custom styles added here.
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from common.tmt import DIAMETER_OPTIONS, CONCRETE_GRADE_OPTIONS
from common.delete_confirm import confirm_delete_dialog
from core.project_manager import auto_save_if_active
from core.summary_ui import render_module_summary_section
from modules.column.models import (
    get_default_column,
    get_default_lift_wall_segment,
    get_default_column_zone,
    get_default_lift_zone,
)
from modules.column.calculator import calculate_column_item, calculate_lift_item
from common.edit_state import enter_edit_mode, clear_widget_state


# ── Zone renderers ────────────────────────────────────────────────────────────

def _render_column_zones(existing_zones: list, num_zones: int) -> list:
    """Render column zone inputs. Returns list of zone dicts."""
    zones = list(existing_zones) if existing_zones else []
    # Pad or trim to match num_zones
    while len(zones) < num_zones:
        zones.append(get_default_column_zone())
    zones = zones[:num_zones]

    updated = []
    for i in range(num_zones):
        z = zones[i]
        st.markdown(f"**Zone {i+1}**")
        c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
        with c1:
            name = st.text_input("Zone Name", value=z.get("zone_name", ""),
                                 key=f"cz_name_{i}",
                                 placeholder=f"e.g. Foundation to 1st")
        with c2:
            fh = st.number_input("Floor Height (mm)", min_value=100,
                                 value=int(z.get("floor_height_mm", 3000)),
                                 step=100, key=f"cz_fh_{i}")
        with c3:
            nf = st.number_input("Floors", min_value=1,
                                 value=int(z.get("num_floors", 1)),
                                 step=1, key=f"cz_nf_{i}")
        
        # Handle backward compatibility: fallback to num_bars/bar_diameter_mm
        bar_groups_data = z.get("bar_groups", [])
        if not bar_groups_data:
            bar_groups_data = [{
                "group_name": "Group 1",
                "num_bars": int(z.get("num_bars", 4)),
                "diameter_mm": int(z.get("bar_diameter_mm", 16))
            }]
            
        with c4:
            num_groups = st.number_input("Vertical Bar Groups", min_value=1, max_value=5,
                                         value=len(bar_groups_data), step=1, key=f"cz_ngrp_{i}")
            
        # Pad or trim bar groups
        while len(bar_groups_data) < num_groups:
            bar_groups_data.append({"group_name": f"Group {len(bar_groups_data)+1}", "num_bars": 1, "diameter_mm": 12})
        bar_groups_data = bar_groups_data[:num_groups]
        
        updated_groups = []
        for j in range(num_groups):
            g = bar_groups_data[j]
            gc1, gc2, gc3 = st.columns([3, 2, 2])
            with gc1:
                g_name = st.text_input(f"Group {j+1} Name (Optional)", value=g.get("group_name", ""), key=f"cz_{i}_gname_{j}")
            with gc2:
                g_nb = st.number_input(f"Bars (Grp {j+1})", min_value=1, value=int(g.get("num_bars", 1)), step=1, key=f"cz_{i}_gnb_{j}")
            with gc3:
                saved_dia = g.get("diameter_mm", 12)
                dia_idx = DIAMETER_OPTIONS.index(saved_dia) if saved_dia in DIAMETER_OPTIONS else 2
                g_dia = st.selectbox(f"Dia (Grp {j+1}) (mm)", DIAMETER_OPTIONS, index=dia_idx, key=f"cz_{i}_gdia_{j}")
            
            updated_groups.append({
                "group_name": g_name,
                "num_bars": g_nb,
                "diameter_mm": g_dia
            })

        updated.append({
            "zone_name": name,
            "floor_height_mm": fh,
            "num_floors": nf,
            "bar_groups": updated_groups,
            "remarks": "",
        })
    return updated


def _render_lift_zones(existing_zones: list, num_zones: int) -> list:
    """Render lift wall zone inputs. Returns list of zone dicts."""
    zones = list(existing_zones) if existing_zones else []
    while len(zones) < num_zones:
        zones.append(get_default_lift_zone())
    zones = zones[:num_zones]

    updated = []
    for i in range(num_zones):
        z = zones[i]
        st.markdown(f"**Zone {i+1}**")
        c1, c2, c3 = st.columns([3, 2, 1])
        with c1:
            name = st.text_input("Zone Name", value=z.get("zone_name", ""),
                                 key=f"lz_name_{i}",
                                 placeholder=f"e.g. Foundation to 1st")
        with c2:
            fh = st.number_input("Floor Height (mm)", min_value=100,
                                 value=int(z.get("floor_height_mm", 3000)),
                                 step=100, key=f"lz_fh_{i}")
        with c3:
            nf = st.number_input("Floors", min_value=1,
                                 value=int(z.get("num_floors", 1)),
                                 step=1, key=f"lz_nf_{i}")

        r1, r2, r3, r4 = st.columns(4)
        saved_vdia = z.get("vertical_diameter_mm", 12)
        vdia_idx = DIAMETER_OPTIONS.index(saved_vdia) if saved_vdia in DIAMETER_OPTIONS else 2
        saved_hdia = z.get("horizontal_diameter_mm", 10)
        hdia_idx = DIAMETER_OPTIONS.index(saved_hdia) if saved_hdia in DIAMETER_OPTIONS else 1
        with r1:
            vdia = st.selectbox("Vert Dia (mm)", DIAMETER_OPTIONS, index=vdia_idx,
                                key=f"lz_vdia_{i}")
        with r2:
            vsp = st.number_input("Vert Spacing", min_value=50,
                                  value=int(z.get("vertical_spacing_mm", 150)),
                                  step=25, key=f"lz_vsp_{i}")
        with r3:
            hdia = st.selectbox("Horiz Dia (mm)", DIAMETER_OPTIONS, index=hdia_idx,
                                key=f"lz_hdia_{i}")
        with r4:
            hsp = st.number_input("Horiz Spacing", min_value=50,
                                  value=int(z.get("horizontal_spacing_mm", 200)),
                                  step=25, key=f"lz_hsp_{i}")

        updated.append({
            "zone_name": name,
            "floor_height_mm": fh,
            "num_floors": nf,
            "vertical_diameter_mm": vdia,
            "vertical_spacing_mm": vsp,
            "horizontal_diameter_mm": hdia,
            "horizontal_spacing_mm": hsp,
            "remarks": "",
        })
    return updated


# ── BBS Analysis renderer ─────────────────────────────────────────────────────

def _render_analysis(items: list, mark_key: str, module_label: str):
    if not items:
        return
    st.markdown(f"## 🔍 {module_label} Analysis")
    for item in items:
        mark = item.get(mark_key, "")
        with st.expander(f"📊 {mark}  ·  Steel: {item.get('total_steel_kg', 0):.2f} kg  ·  RMC: {item.get('total_rmc_m3', 0):.3f} m³", expanded=False):
            m1, m2 = st.columns(2)
            with m1:
                st.markdown(
                    f"<div class='metric-card'><div class='metric-value'>{item.get('total_steel_kg', 0):.2f}</div>"
                    f"<div class='metric-label'>Total Steel (kg)</div></div>", unsafe_allow_html=True)
            with m2:
                st.markdown(
                    f"<div class='metric-card'><div class='metric-value'>{item.get('total_rmc_m3', 0):.3f}</div>"
                    f"<div class='metric-label'>Total RMC (m³)</div></div>", unsafe_allow_html=True)

            bbs_rows = item.get("bbs_rows", [])
            bbs_df = pd.DataFrame(bbs_rows) if bbs_rows else pd.DataFrame()

            tab_bbs, tab_dia = st.tabs(["📋 BBS Table", "📊 Diameter Summary"])
            with tab_bbs:
                if not bbs_df.empty:
                    display_cols = [c for c in [
                        "component", "bar_type", "zone", "diameter_mm",
                        "cutting_length_mm", "total_qty",
                        "total_length_m", "unit_weight_kg_m", "total_weight_kg",
                    ] if c in bbs_df.columns]
                    st.dataframe(bbs_df[display_cols], use_container_width=True, hide_index=True)
                else:
                    st.info("No BBS rows.")

            with tab_dia:
                if not bbs_df.empty and "diameter_mm" in bbs_df.columns:
                    dia_sum = (
                        bbs_df.groupby("diameter_mm")["total_weight_kg"]
                        .sum().reset_index()
                        .rename(columns={"diameter_mm": "Diameter (mm)", "total_weight_kg": "Total Weight (kg)"})
                    )
                    st.dataframe(dia_sum, use_container_width=True, hide_index=True)
                    fig, ax = plt.subplots(figsize=(6, 3), facecolor="#1a1a2e")
                    ax.set_facecolor("#0f0f23")
                    colors = ["#00d4ff", "#7b2ff7", "#ff6b6b", "#81c784", "#ffaa00"]
                    ax.bar([f"T{d}mm" for d in dia_sum["Diameter (mm)"]], dia_sum["Total Weight (kg)"],
                           color=colors[:len(dia_sum)])
                    ax.set_title("Steel by Diameter", color="#ffffff", fontsize=10)
                    ax.tick_params(colors="#aaaacc", labelsize=8)
                    ax.set_ylabel("Weight (kg)", color="#aaaacc", fontsize=8)
                    for spine in ax.spines.values():
                        spine.set_edgecolor("#333366")
                    plt.tight_layout()
                    st.pyplot(fig, use_container_width=True)
                    plt.close(fig)


# ── Saved list manager (generic) ──────────────────────────────────────────────

def _render_saved_list(items: list, mark_key: str, editing_key: str, label: str) -> None:
    if not items:
        st.info(f"No {label} saved yet. Use the form below to add one.")
        return

    st.markdown(f"### 📦 Saved {label}s")
    summary_rows = []
    for item in items:
        row = {
            f"{label} Mark": item.get(mark_key, ""),
            "Steel (kg)": round(item.get("total_steel_kg", 0), 2),
            "RMC (m³)": round(item.get("total_rmc_m3", 0), 3),
        }
        summary_rows.append(row)
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)
    col_mgmt, col_reset = st.columns([3, 1])
    with col_mgmt:
        marks = [s[mark_key] for s in items]
        sel_mark = st.selectbox(f"Select {label} to Manage", marks, key=f"{editing_key}_sel_mark")
        sel_real_idx = marks.index(sel_mark)

        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("✏️ Edit", key=f"{editing_key}_btn_edit", use_container_width=True):
                st.session_state[editing_key] = sel_real_idx
                from common.edit_state import hydrate_widget_state
                if label == "Column":
                    mapping = build_column_edit_mapping(items[sel_real_idx])
                else:
                    mapping = build_lift_edit_mapping(items[sel_real_idx])
                hydrate_widget_state(mapping)
                st.rerun()
        with c2:
            if st.button("📄 Duplicate", key=f"{editing_key}_btn_dup", use_container_width=True):
                import copy
                dup = copy.deepcopy(items[sel_real_idx])
                dup[mark_key] = dup[mark_key] + "_Copy"
                items.append(dup)
                auto_save_if_active()
                st.success(f"Duplicated as {dup[mark_key]}")
                st.rerun()
        with c3:
            if st.button("🗑️ Delete", key=f"{editing_key}_btn_del", use_container_width=True):
                def _do_delete_col_item():
                    edit_idx = st.session_state.get(editing_key)
                    if edit_idx == sel_real_idx:
                        st.session_state[editing_key] = None
                    elif edit_idx is not None and edit_idx > sel_real_idx:
                        st.session_state[editing_key] -= 1
                    items.pop(sel_real_idx)
                    auto_save_if_active()
                    st.success(f"Deleted: {sel_mark}")

                confirm_delete_dialog(
                    item_label=f"{label} '{sel_mark}'",
                    required_phrase="Delete",
                    on_confirm=_do_delete_col_item,
                    key_prefix=f"del_{editing_key}_item",
                )
    with col_reset:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button(f"⚠️ Delete All {label}s", key=f"{editing_key}_btn_reset"):
            def _do_reset_col_items():
                items.clear()
                st.session_state[editing_key] = None
                auto_save_if_active()

            confirm_delete_dialog(
                item_label=f"ALL saved {label}s",
                required_phrase="Delete All",
                on_confirm=_do_reset_col_items,
                key_prefix=f"del_{editing_key}_all",
            )


def build_column_edit_mapping(record: dict) -> dict:
    inp = record.get("inputs", {})
    mapping = {
        "col_mark": record.get("column_mark", "C-1"),
        "col_rep": int(inp.get("column_repetition", 1)),
        "col_width": float(inp.get("width_mm", 300)),
        "col_breadth": float(inp.get("breadth_mm", 450)),
        "col_cover": float(inp.get("clear_cover_mm", 40)),
        "col_bldg_h": float(inp.get("total_building_height_mm", 3000)),
        "col_stdia": int(inp.get("stirrup_diameter_mm", 8)),
        "col_stsp": float(inp.get("stirrup_spacing_mm", 150)),
        "col_vert_lap": int(inp.get("vertical_lap_multiplier", 50)),
        "col_stlap": int(inp.get("stirrup_lap_multiplier", 9)),
    }
    zones = inp.get("zones", [])
    mapping["col_num_zones"] = len(zones) if zones else 1
    
    for i, z in enumerate(zones):
        mapping[f"cz_name_{i}"] = z.get("zone_name", "")
        mapping[f"cz_fh_{i}"] = int(z.get("floor_height_mm", 3000))
        mapping[f"cz_nf_{i}"] = int(z.get("num_floors", 1))
        
        # Hydrate groups
        b_groups = z.get("bar_groups", [])
        if not b_groups:
            b_groups = [{
                "group_name": "Group 1",
                "num_bars": int(z.get("num_bars", 4)),
                "diameter_mm": int(z.get("bar_diameter_mm", 16))
            }]
        mapping[f"cz_ngrp_{i}"] = len(b_groups)
        for j, g in enumerate(b_groups):
            mapping[f"cz_{i}_gname_{j}"] = g.get("group_name", "")
            mapping[f"cz_{i}_gnb_{j}"] = int(g.get("num_bars", 1))
            mapping[f"cz_{i}_gdia_{j}"] = int(g.get("diameter_mm", 12))
            
    mapping["col_rmc_en"] = inp.get("rmc_enabled", True)
    mapping["col_conc"] = inp.get("concrete_grade") or record.get("concrete_grade") or "M30"
    return mapping

def build_lift_edit_mapping(record: dict) -> dict:
    inp = record.get("inputs", {})
    mapping = {
        "lw_mark": record.get("wall_mark", "LW-1"),
        "lw_rep": int(inp.get("wall_repetition", 1)),
        "lw_len": float(inp.get("wall_length_mm", 2000)),
        "lw_thick": float(inp.get("wall_thickness_mm", 200)),
        "lw_cover": float(inp.get("clear_cover_mm", 40)),
        "lw_total_h": float(inp.get("total_lift_height_mm", 3000)),
        "lw_vlap": int(inp.get("vertical_lap_multiplier", 50)),
        "lw_hlap": int(inp.get("horizontal_lap_multiplier", 50)),
        "lw_2face": inp.get("two_face", True),
    }
    zones = inp.get("zones", [])
    mapping["lw_num_zones"] = len(zones) if zones else 1
    for i, z in enumerate(zones):
        mapping[f"lz_name_{i}"] = z.get("zone_name", "")
        mapping[f"lz_fh_{i}"] = int(z.get("floor_height_mm", 3000))
        mapping[f"lz_nf_{i}"] = int(z.get("num_floors", 1))
        mapping[f"lz_vdia_{i}"] = int(z.get("vertical_diameter_mm", 12))
        mapping[f"lz_vsp_{i}"] = int(z.get("vertical_spacing_mm", 150))
        mapping[f"lz_hdia_{i}"] = int(z.get("horizontal_diameter_mm", 10))
        mapping[f"lz_hsp_{i}"] = int(z.get("horizontal_spacing_mm", 200))
    
    mapping["lw_rmc_en"] = inp.get("rmc_enabled", True)
    mapping["lw_conc"] = inp.get("concrete_grade") or record.get("concrete_grade") or "M30"
    return mapping


# ── Forms ─────────────────────────────────────────────────────────────────────

def _render_column_section():
    items = st.session_state.columns_list
    editing_key = "editing_column_index"

    _render_saved_list(items, "column_mark", editing_key, "Column")

    st.markdown("---")

    is_editing = st.session_state.get(editing_key) is not None
    if is_editing:
        idx = st.session_state[editing_key]
        edit_rec = items[idx] if idx < len(items) else get_default_column()
    else:
        edit_rec = get_default_column()

    inp = edit_rec.get("inputs", get_default_column()["inputs"])

    expander_title = (
        f"✏️ Edit Column: {edit_rec.get('column_mark', '')}"
        if is_editing else "➕ Add New Column"
    )

    with st.expander(expander_title, expanded=True):
        # ── Identification ────────────────────────────────────────────────
        st.markdown("<div class='section-header'>🔖 Column Identification</div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            col_mark = st.text_input("Column Mark", value=edit_rec.get("column_mark", "C-1"), key="col_mark")
        with c2:
            col_rep = st.number_input("Column Repetition (No. of same columns)",
                                      min_value=1,
                                      value=int(inp.get("column_repetition", 1)),
                                      step=1, key="col_rep")

        # ── Geometry ──────────────────────────────────────────────────────
        st.markdown("<div class='section-header'>📐 Column Dimensions</div>", unsafe_allow_html=True)
        g1, g2, g3, g4 = st.columns(4)
        with g1:
            width = st.number_input("Width (mm)", min_value=100,
                                    value=int(inp.get("width_mm", 300)),
                                    step=25, key="col_width")
        with g2:
            breadth = st.number_input("Breadth (mm)", min_value=100,
                                      value=int(inp.get("breadth_mm", 300)),
                                      step=25, key="col_breadth")
        with g3:
            cover = st.number_input("Clear Cover (mm)", min_value=0,
                                    value=int(inp.get("clear_cover_mm", 40)),
                                    step=5, key="col_cover")
        with g4:
            total_bldg_h = st.number_input("Total Building Height (mm)",
                                           min_value=100,
                                           value=int(inp.get("total_building_height_mm", 30000)),
                                           step=500, key="col_bldg_h")

        # ── Stirrups ──────────────────────────────────────────────────────
        st.markdown("<div class='section-header'>🔗 Stirrups</div>", unsafe_allow_html=True)
        s1, s2, s3, s4 = st.columns(4)
        saved_stdia = inp.get("stirrup_diameter_mm", 8)
        stdia_idx = DIAMETER_OPTIONS.index(saved_stdia) if saved_stdia in DIAMETER_OPTIONS else 1
        with s1:
            stirrup_dia = st.selectbox("Stirrup Dia (mm)", DIAMETER_OPTIONS,
                                       index=stdia_idx, key="col_stdia")
        with s2:
            stirrup_sp = st.number_input("Stirrup Spacing (mm)", min_value=50,
                                         value=int(inp.get("stirrup_spacing_mm", 150)),
                                         step=25, key="col_stsp")
        with s3:
            vert_lap = st.number_input("Vert Lap Mult (×D)", min_value=1,
                                       value=int(inp.get("vertical_lap_multiplier", 50)),
                                       step=1, key="col_vert_lap")
        with s4:
            stirrup_lap_mult = st.number_input("Stirrup Lap Mult (×D)", min_value=1,
                                               value=int(inp.get("stirrup_lap_multiplier", 9)),
                                               step=1, key="col_stlap")

        # ── Reinforcement Zones ───────────────────────────────────────────
        st.markdown("<div class='section-header'>🔩 Reinforcement Zones</div>", unsafe_allow_html=True)
        saved_zones = inp.get("zones", [get_default_column_zone()])
        num_zones = st.number_input("Number of Reinforcement Zones",
                                    min_value=1, max_value=20,
                                    value=len(saved_zones),
                                    step=1, key="col_num_zones")
        zones_out = _render_column_zones(saved_zones, num_zones)

        # Height validation
        zone_total_h = sum(z["floor_height_mm"] * z["num_floors"] for z in zones_out)
        if zone_total_h != total_bldg_h:
            st.warning(
                f"⚠️ Sum of zone heights ({zone_total_h:,.0f} mm) ≠ "
                f"Total Building Height ({total_bldg_h:,.0f} mm). "
                f"This is allowed but please verify."
            )
        else:
            st.markdown(
                f"<div class='info-box'>✅ Zone heights sum = <b>{zone_total_h:,.0f} mm</b> — matches building height</div>",
                unsafe_allow_html=True)

        # ── RMC ───────────────────────────────────────────────────────────
        st.markdown("<div class='section-header'>🧱 RMC Settings</div>", unsafe_allow_html=True)
        col_rmc_c1, col_rmc_c2 = st.columns(2)
        with col_rmc_c1:
            rmc_en = st.checkbox("Enable RMC Calculation", value=inp.get("rmc_enabled", True), key="col_rmc_en")
        with col_rmc_c2:
            saved_col_conc = inp.get("concrete_grade") or edit_rec.get("concrete_grade") or "M30"
            col_conc_idx = CONCRETE_GRADE_OPTIONS.index(saved_col_conc) if saved_col_conc in CONCRETE_GRADE_OPTIONS else CONCRETE_GRADE_OPTIONS.index("M30")
            col_conc = st.selectbox("Concrete Grade", CONCRETE_GRADE_OPTIONS, index=col_conc_idx, key="col_conc")
        if rmc_en:
            rmc_preview = (width/1000) * (breadth/1000) * (total_bldg_h/1000) * col_rep
            st.markdown(
                f"<div class='info-box'>RMC = {width}×{breadth}×{total_bldg_h} mm × {col_rep} rep = "
                f"<b>{rmc_preview:.4f} m³</b></div>",
                unsafe_allow_html=True)

        # ── Buttons ───────────────────────────────────────────────────────
        st.markdown("---")
        bc1, bc2 = st.columns(2)
        with bc1:
            btn_label = "✅ Update Column" if is_editing else "✅ Calculate & Save Column"
            calc_btn = st.button(btn_label, key="col_calc_btn", type="primary")
        with bc2:
            clear_lbl = "❌ Cancel Edit" if is_editing else "🔄 Clear Form"
            clear_btn = st.button(clear_lbl, key="col_clear_btn")

        if clear_btn:
            if is_editing:
                st.session_state[editing_key] = None
            clear_widget_state("col_")
            clear_widget_state("cz_")
            st.rerun()

        if calc_btn:
            errors = []
            if not col_mark.strip():
                errors.append("Column mark cannot be empty.")
            edit_idx = st.session_state.get(editing_key)
            for i, s in enumerate(items):
                if is_editing and i == edit_idx:
                    continue
                if s["column_mark"] == col_mark.strip():
                    errors.append(f"Column mark '{col_mark}' already exists.")
                    break
            if not zones_out:
                errors.append("At least one reinforcement zone required.")
            for zi, z in enumerate(zones_out):
                if z["floor_height_mm"] <= 0:
                    errors.append(f"Zone {zi+1}: floor height must be > 0.")
                if z["num_floors"] < 1:
                    errors.append(f"Zone {zi+1}: number of floors must be ≥ 1.")
                # Validation for each group in zone
                for gi, g in enumerate(z.get("bar_groups", [])):
                    if g["num_bars"] < 1:
                        errors.append(f"Zone {zi+1}, Group {gi+1}: number of bars must be ≥ 1.")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                assembled_inp = {
                    "width_mm": width,
                    "breadth_mm": breadth,
                    "clear_cover_mm": cover,
                    "total_building_height_mm": total_bldg_h,
                    "column_repetition": col_rep,
                    "stirrup_diameter_mm": stirrup_dia,
                    "stirrup_spacing_mm": stirrup_sp,
                    "vertical_lap_multiplier": vert_lap,
                    "stirrup_lap_multiplier": stirrup_lap_mult,
                    "zones": zones_out,
                    "rmc_enabled": rmc_en,
                    "concrete_grade": col_conc,
                }
                record = {"column_mark": col_mark.strip(), "inputs": assembled_inp}
                try:
                    result = calculate_column_item(record)
                    if is_editing:
                        st.session_state.columns_list[edit_idx] = result
                        st.session_state[editing_key] = None
                        st.success(f"✅ Column **{col_mark}** updated!")
                    else:
                        st.session_state.columns_list.append(result)
                        st.success(f"✅ Column **{col_mark}** saved!")
                    clear_widget_state("col_")
                    clear_widget_state("cz_")
                    auto_save_if_active()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Calculation error: {e}")

    _render_analysis(items, "column_mark", "Column")


# ── Lift Wall section ─────────────────────────────────────────────────────────

def _render_lift_section():
    items = st.session_state.lift_walls_list
    editing_key = "editing_lift_index"

    _render_saved_list(items, "wall_mark", editing_key, "Lift Wall")

    st.markdown("---")

    is_editing = st.session_state.get(editing_key) is not None
    if is_editing:
        idx = st.session_state[editing_key]
        edit_rec = items[idx] if idx < len(items) else get_default_lift_wall_segment()
    else:
        edit_rec = get_default_lift_wall_segment()

    inp = edit_rec.get("inputs", get_default_lift_wall_segment()["inputs"])

    expander_title = (
        f"✏️ Edit Lift Wall: {edit_rec.get('wall_mark', '')}"
        if is_editing else "➕ Add New Lift Wall Segment"
    )

    with st.expander(expander_title, expanded=True):
        # ── Identification ────────────────────────────────────────────────
        st.markdown("<div class='section-header'>🔖 Wall Identification</div>", unsafe_allow_html=True)
        w1, w2 = st.columns(2)
        with w1:
            wall_mark = st.text_input("Wall Segment Mark", value=edit_rec.get("wall_mark", "LW-1"), key="lw_mark")
        with w2:
            wall_rep = st.number_input("Wall Repetition",
                                       min_value=1,
                                       value=int(inp.get("wall_repetition", 1)),
                                       step=1, key="lw_rep")

        # ── Geometry ──────────────────────────────────────────────────────
        st.markdown("<div class='section-header'>📐 Wall Dimensions</div>", unsafe_allow_html=True)
        wg1, wg2, wg3, wg4 = st.columns(4)
        with wg1:
            wall_len = st.number_input("Wall Length (mm)", min_value=100,
                                       value=int(inp.get("wall_length_mm", 3000)),
                                       step=100, key="lw_len")
        with wg2:
            wall_thick = st.number_input("Wall Thickness (mm)", min_value=50,
                                          value=int(inp.get("wall_thickness_mm", 200)),
                                          step=25, key="lw_thick")
        with wg3:
            lw_cover = st.number_input("Clear Cover (mm)", min_value=0,
                                       value=int(inp.get("clear_cover_mm", 40)),
                                       step=5, key="lw_cover")
        with wg4:
            total_lift_h = st.number_input(
                "Total Lift Height (mm)",
                min_value=100,
                value=int(inp.get("total_lift_height_mm", 36000)),
                step=500, key="lw_total_h",
                help="Usually 1-2 floors taller than building height (lift room / roof access)")

        # ── Lap multipliers ───────────────────────────────────────────────
        st.markdown("<div class='section-header'>🔗 Lap / Hook Settings</div>", unsafe_allow_html=True)
        lm1, lm2 = st.columns(2)
        with lm1:
            lw_vert_lap = st.number_input("Vert Lap Mult (×D)", min_value=1,
                                          value=int(inp.get("vertical_lap_multiplier", 50)),
                                          step=1, key="lw_vlap")
        with lm2:
            lw_horiz_lap = st.number_input("Horiz Lap Mult (×D)", min_value=1,
                                           value=int(inp.get("horizontal_lap_multiplier", 9)),
                                           step=1, key="lw_hlap")

        two_face = st.checkbox("Two-Face Reinforcement", value=inp.get("two_face", True), key="lw_2face")
        if two_face:
            st.markdown("<div class='info-box'>Both faces reinforced – all bar quantities × 2</div>", unsafe_allow_html=True)

        # ── Reinforcement Zones ───────────────────────────────────────────
        st.markdown("<div class='section-header'>🔩 Reinforcement Zones</div>", unsafe_allow_html=True)
        saved_lz = inp.get("zones", [get_default_lift_zone()])
        lw_num_zones = st.number_input("Number of Reinforcement Zones",
                                       min_value=1, max_value=20,
                                       value=len(saved_lz),
                                       step=1, key="lw_num_zones")
        lw_zones_out = _render_lift_zones(saved_lz, lw_num_zones)

        # Height validation
        lw_zone_total_h = sum(z["floor_height_mm"] * z["num_floors"] for z in lw_zones_out)
        if lw_zone_total_h != total_lift_h:
            st.warning(
                f"⚠️ Sum of zone heights ({lw_zone_total_h:,.0f} mm) ≠ "
                f"Total Lift Height ({total_lift_h:,.0f} mm). "
                f"This is allowed but please verify."
            )
        else:
            st.markdown(
                f"<div class='info-box'>✅ Zone heights sum = <b>{lw_zone_total_h:,.0f} mm</b> — matches lift height</div>",
                unsafe_allow_html=True)

        # ── RMC ───────────────────────────────────────────────────────────
        st.markdown("<div class='section-header'>🧱 RMC Settings</div>", unsafe_allow_html=True)
        lw_rmc_c1, lw_rmc_c2 = st.columns(2)
        with lw_rmc_c1:
            lw_rmc_en = st.checkbox("Enable RMC Calculation", value=inp.get("rmc_enabled", True), key="lw_rmc_en")
        with lw_rmc_c2:
            saved_lw_conc = inp.get("concrete_grade") or edit_rec.get("concrete_grade") or "M30"
            lw_conc_idx = CONCRETE_GRADE_OPTIONS.index(saved_lw_conc) if saved_lw_conc in CONCRETE_GRADE_OPTIONS else CONCRETE_GRADE_OPTIONS.index("M30")
            lw_conc = st.selectbox("Concrete Grade", CONCRETE_GRADE_OPTIONS, index=lw_conc_idx, key="lw_conc")
        if lw_rmc_en:
            rmc_preview = (wall_len/1000) * (wall_thick/1000) * (total_lift_h/1000) * wall_rep
            st.markdown(
                f"<div class='info-box'>RMC = {wall_len}×{wall_thick}×{total_lift_h} mm × {wall_rep} rep = "
                f"<b>{rmc_preview:.4f} m³</b></div>",
                unsafe_allow_html=True)

        # ── Buttons ───────────────────────────────────────────────────────
        st.markdown("---")
        lbc1, lbc2 = st.columns(2)
        with lbc1:
            lw_btn_label = "✅ Update Wall" if is_editing else "✅ Calculate & Save Wall"
            lw_calc_btn = st.button(lw_btn_label, key="lw_calc_btn", type="primary")
        with lbc2:
            lw_clear_lbl = "❌ Cancel Edit" if is_editing else "🔄 Clear Form"
            lw_clear_btn = st.button(lw_clear_lbl, key="lw_clear_btn")

        if lw_clear_btn:
            if is_editing:
                st.session_state[editing_key] = None
            clear_widget_state("lw_")
            clear_widget_state("lz_")
            st.rerun()

        if lw_calc_btn:
            errors = []
            if not wall_mark.strip():
                errors.append("Wall mark cannot be empty.")
            edit_idx = st.session_state.get(editing_key)
            for i, s in enumerate(items):
                if is_editing and i == edit_idx:
                    continue
                if s["wall_mark"] == wall_mark.strip():
                    errors.append(f"Wall mark '{wall_mark}' already exists.")
                    break
            if not lw_zones_out:
                errors.append("At least one reinforcement zone required.")
            for zi, z in enumerate(lw_zones_out):
                if z["floor_height_mm"] <= 0:
                    errors.append(f"Zone {zi+1}: floor height must be > 0.")
                if z["num_floors"] < 1:
                    errors.append(f"Zone {zi+1}: number of floors must be ≥ 1.")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                assembled_lw_inp = {
                    "wall_length_mm": wall_len,
                    "wall_thickness_mm": wall_thick,
                    "clear_cover_mm": lw_cover,
                    "total_lift_height_mm": total_lift_h,
                    "wall_repetition": wall_rep,
                    "vertical_lap_multiplier": lw_vert_lap,
                    "horizontal_lap_multiplier": lw_horiz_lap,
                    "two_face": two_face,
                    "zones": lw_zones_out,
                    "rmc_enabled": lw_rmc_en,
                    "concrete_grade": lw_conc,
                }
                record = {"wall_mark": wall_mark.strip(), "inputs": assembled_lw_inp}
                try:
                    result = calculate_lift_item(record)
                    if is_editing:
                        st.session_state.lift_walls_list[edit_idx] = result
                        st.session_state[editing_key] = None
                        st.success(f"✅ Lift Wall **{wall_mark}** updated!")
                    else:
                        st.session_state.lift_walls_list.append(result)
                        st.success(f"✅ Lift Wall **{wall_mark}** saved!")
                    clear_widget_state("lw_")
                    clear_widget_state("lz_")
                    auto_save_if_active()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Calculation error: {e}")

    _render_analysis(items, "wall_mark", "Lift Wall")

# ── Main page entry ───────────────────────────────────────────────────────────

def render_column_page():
    """Entry point called by core/router.py."""
    st.markdown("## 🏛️ Columns & Lift Walls")

    st.markdown("<div class='section-header'>🔧 Module Selection</div>", unsafe_allow_html=True)
    col_en = st.toggle("🏛️ Enable Column Calculation", value=st.session_state.get("col_section_enabled", True), key="col_section_enabled")
    lift_en = st.toggle("🛗 Enable Lift Wall Calculation", value=st.session_state.get("lift_section_enabled", False), key="lift_section_enabled")

    if not col_en and not lift_en:
        st.info("Enable at least one section above to begin.")
        return

    if col_en:
        st.markdown("---")
        st.markdown("### 🏛️ Column Calculator")
        _render_column_section()
        render_module_summary_section("column", "columns_list")

    if lift_en:
        st.markdown("---")
        st.markdown("### 🛗 Lift Wall Calculator")
        _render_lift_section()
        render_module_summary_section("lift_wall", "lift_walls_list")
