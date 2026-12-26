"""
ui.py – Streamlit UI for the Beams parent module.
Contains three toggleable sections: Regular, Plinth, Tie Beams.
All share the same form logic, filtered by beam_type.
CSS/theming: inherited from app.py.
"""

import copy
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from common.tmt import DIAMETER_OPTIONS, CONCRETE_GRADE_OPTIONS
from common.delete_confirm import confirm_delete_dialog
from core.project_manager import auto_save_if_active
from core.summary_ui import render_module_summary_section
from modules.beam.models import get_default_beam
from modules.beam.calculator import calculate_beam_item
from common.edit_state import enter_edit_mode, clear_widget_state


# ── Analysis renderer ─────────────────────────────────────────────────────────

def _render_beam_analysis(items: list, type_filter: str | None = None):
    """Render per-item analysis. If type_filter set, show only that type."""
    filtered = [b for b in items if (type_filter is None or b.get("beam_type") == type_filter)]
    if not filtered:
        return
    label = type_filter.capitalize() + " Beam" if type_filter else "Beam"
    st.markdown(f"## 🔍 {label} Analysis")
    for item in filtered:
        mark = item.get("beam_mark", "")
        btype = item.get("beam_type", "regular").capitalize()
        with st.expander(f"📊 {mark} ({btype})  ·  Steel: {item.get('total_steel_kg', 0):.2f} kg  ·  RMC: {item.get('total_rmc_m3', 0):.3f} m³", expanded=False):
            m1, m2, m3 = st.columns(3)
            with m1:
                st.markdown(
                    f"<div class='metric-card'><div class='metric-value'>{item.get('total_steel_kg', 0):.2f}</div>"
                    f"<div class='metric-label'>Total Steel (kg)</div></div>", unsafe_allow_html=True)
            with m2:
                st.markdown(
                    f"<div class='metric-card'><div class='metric-value'>{item.get('total_rmc_m3', 0):.3f}</div>"
                    f"<div class='metric-label'>Total RMC (m³)</div></div>", unsafe_allow_html=True)
            with m3:
                st.markdown(
                    f"<div class='metric-card'><div class='metric-value'>{item.get('total_repetition', 1)}</div>"
                    f"<div class='metric-label'>Total Repetition</div></div>", unsafe_allow_html=True)

            bbs_rows = item.get("bbs_rows", [])
            bbs_df = pd.DataFrame(bbs_rows) if bbs_rows else pd.DataFrame()

            tab_bbs, tab_dia = st.tabs(["📋 BBS Table", "📊 Diameter Summary"])
            with tab_bbs:
                if not bbs_df.empty:
                    display_cols = [c for c in [
                        "component", "bar_type", "diameter_mm",
                        "cutting_length_mm", "qty_per_beam", "total_repetition",
                        "total_qty", "total_length_m", "unit_weight_kg_m", "total_weight_kg",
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


# ── State Hydration ─────────────────────────────────────────────────────────────

def build_beam_edit_mapping(record: dict, kp: str) -> dict:
    """Build the dictionary of widget keys and their saved values for a beam."""
    inp = record.get("inputs", {})
    mapping = {
        f"{kp}_mark": record.get("beam_mark", ""),
        f"{kp}_rep": inp.get("repetition_per_floor", 1),
        f"{kp}_nfl": inp.get("num_floors", 1),
        f"{kp}_len": inp.get("beam_length_mm", 5000),
        f"{kp}_wid": inp.get("beam_width_mm", 300),
        f"{kp}_dep": inp.get("beam_depth_mm", 450),
        f"{kp}_cov": inp.get("clear_cover_mm", 25),
        f"{kp}_vlap": inp.get("vertical_lap_multiplier", 50),
        f"{kp}_slap": inp.get("stirrup_lap_multiplier", 9),
        
        f"{kp}_top_n": inp.get("top_num_bars", 2),
        f"{kp}_top_dia": inp.get("top_diameter_mm", 16),
        f"{kp}_bot_n": inp.get("bottom_num_bars", 3),
        f"{kp}_bot_dia": inp.get("bottom_diameter_mm", 16),
        
        f"{kp}_rmc": inp.get("rmc_enabled", True),
        f"{kp}_conc": inp.get("concrete_grade") or record.get("concrete_grade") or "M30",
    }

    add_cfg = inp.get("additional_bars", {})
    for loc_key in ["top_left", "top_right", "bottom_middle"]:
        raw = add_cfg.get(loc_key, [])
        items_list = [raw] if isinstance(raw, dict) and raw.get("enabled") else (raw if isinstance(raw, list) else [])
        
        en = len(items_list) > 0
        mapping[f"{kp}_{loc_key}_en"] = en
        if en:
            mapping[f"{kp}_{loc_key}_ng"] = len(items_list)
            for i, grp_data in enumerate(items_list):
                mapping[f"{kp}_{loc_key}_gnm_{i}"] = grp_data.get("group_name", f"Group {i+1}")
                mapping[f"{kp}_{loc_key}_gn_{i}"] = grp_data.get("num_bars", 1)
                mapping[f"{kp}_{loc_key}_gd_{i}"] = grp_data.get("diameter_mm", 12)
                mode = grp_data.get("length_mode", "default")
                mapping[f"{kp}_{loc_key}_lm_{i}"] = "Specified Length" if mode == "specified" else "Default / Percentage"
                if mode == "default":
                    default_pct = 0.70 if loc_key == "bottom_middle" else 0.30
                    mapping[f"{kp}_{loc_key}_pct_{i}"] = float(grp_data.get("percentage") if grp_data.get("percentage") is not None else default_pct)
                else:
                    mapping[f"{kp}_{loc_key}_spec_{i}"] = float(grp_data.get("specified_length_mm") or 0.0)
                
    st_cfg_sup = inp.get("stirrup_support", {"diameter_mm": 8, "spacing_mm": 100})
    st_cfg_span = inp.get("stirrup_span", {"diameter_mm": 8, "spacing_mm": 150})
    
    mapping[f"{kp}_sup_dia"] = st_cfg_sup.get("diameter_mm", 8)
    mapping[f"{kp}_sup_sp"] = st_cfg_sup.get("spacing_mm", 100)
    mapping[f"{kp}_span_dia"] = st_cfg_span.get("diameter_mm", 8)
    mapping[f"{kp}_span_sp"] = st_cfg_span.get("spacing_mm", 150)
    
    return mapping

# ── Saved list manager ────────────────────────────────────────────────────────

def _render_saved_beam_list(items: list, beam_type: str, editing_key: str) -> None:
    """Show saved beams for a given type with Edit/Dup/Delete."""
    filtered_indices = [(i, b) for i, b in enumerate(items) if b.get("beam_type") == beam_type]
    type_label = beam_type.capitalize() + " Beam"

    if not filtered_indices:
        st.info(f"No {type_label}s saved yet. Use the form below to add one.")
        return

    st.markdown(f"### 📦 Saved {type_label}s")
    summary_rows = []
    for _, item in filtered_indices:
        inp = item.get("inputs", {})
        summary_rows.append({
            "Mark": item.get("beam_mark", ""),
            "L×W×D (mm)": f"{inp.get('beam_length_mm',0)}×{inp.get('beam_width_mm',0)}×{inp.get('beam_depth_mm',0)}",
            "Rep": item.get("total_repetition", 1),
            "Steel (kg)": round(item.get("total_steel_kg", 0), 2),
            "RMC (m³)": round(item.get("total_rmc_m3", 0), 3),
        })
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

    col_mgmt, col_reset = st.columns([3, 1])
    with col_mgmt:
        marks = [items[i]["beam_mark"] for i, _ in filtered_indices]
        real_indices = [i for i, _ in filtered_indices]
        sel_mark = st.selectbox(f"Select {type_label} to Manage", marks,
                                key=f"{editing_key}_sel_mark")
        sel_local_idx = marks.index(sel_mark)
        sel_real_idx = real_indices[sel_local_idx]
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("✏️ Edit", key=f"{editing_key}_btn_edit", use_container_width=True):
                mapping = build_beam_edit_mapping(items[sel_real_idx], f"bm_{beam_type}")
                # We use the generic editing_key here (e.g. edit_beam_regular_index) instead of just the module name
                # because beams are split into regular/plinth/tie. 
                # enter_edit_mode expects module_name, so we pass editing_key directly but we don't really use the '{module_name}_editing' state.
                # Actually, the beam UI already uses st.session_state[editing_key] to track edit mode.
                st.session_state[editing_key] = sel_real_idx
                from common.edit_state import hydrate_widget_state
                hydrate_widget_state(mapping)
                st.rerun()
        with c2:
            if st.button("📄 Duplicate", key=f"{editing_key}_btn_dup", use_container_width=True):
                dup = copy.deepcopy(items[sel_real_idx])
                dup["beam_mark"] = dup["beam_mark"] + "_Copy"
                items.append(dup)
                auto_save_if_active()
                st.success(f"Duplicated as {dup['beam_mark']}")
                st.rerun()
        with c3:
            if st.button("🗑️ Delete", key=f"{editing_key}_btn_del", use_container_width=True):
                def _do_delete_beam():
                    edit_idx = st.session_state.get(editing_key)
                    if edit_idx == sel_real_idx:
                        st.session_state[editing_key] = None
                    elif edit_idx is not None and edit_idx > sel_real_idx:
                        st.session_state[editing_key] -= 1
                    items.pop(sel_real_idx)
                    auto_save_if_active()
                    st.success(f"Deleted: {sel_mark}")

                confirm_delete_dialog(
                    item_label=f"{type_label} '{sel_mark}'",
                    required_phrase="Delete",
                    on_confirm=_do_delete_beam,
                    key_prefix=f"del_{editing_key}_item",
                )
    with col_reset:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button(f"⚠️ Delete All {type_label}s", key=f"{editing_key}_btn_reset"):
            def _do_reset_beams():
                to_remove = sorted([i for i, _ in filtered_indices], reverse=True)
                for idx in to_remove:
                    items.pop(idx)
                st.session_state[editing_key] = None
                auto_save_if_active()

            confirm_delete_dialog(
                item_label=f"ALL saved {type_label}s",
                required_phrase="Delete All",
                on_confirm=_do_reset_beams,
                key_prefix=f"del_{editing_key}_all",
            )


# ── Beam form ─────────────────────────────────────────────────────────────────

def _render_beam_form(items: list, beam_type: str, editing_key: str):
    """Add/Edit form for a beam of given type."""
    is_editing = st.session_state.get(editing_key) is not None
    if is_editing:
        idx = st.session_state[editing_key]
        if idx < len(items) and items[idx].get("beam_type") == beam_type:
            edit_rec = items[idx]
        else:
            edit_rec = get_default_beam()
            edit_rec["beam_type"] = beam_type
            st.session_state[editing_key] = None
            is_editing = False
    else:
        edit_rec = get_default_beam()
        edit_rec["beam_type"] = beam_type

    inp = edit_rec.get("inputs", get_default_beam()["inputs"])
    type_label = beam_type.capitalize() + " Beam"
    kp = f"bm_{beam_type}"  # key prefix

    expander_title = (
        f"✏️ Edit {type_label}: {edit_rec.get('beam_mark', '')}"
        if is_editing else f"➕ Add New {type_label}"
    )

    with st.expander(expander_title, expanded=True):
        # ── Identification ────────────────────────────────────────────
        st.markdown("<div class='section-header'>🔖 Beam Identification</div>", unsafe_allow_html=True)
        id1, id2, id3 = st.columns(3)
        with id1:
            beam_mark = st.text_input("Beam Mark", value=edit_rec.get("beam_mark", "B-1"),
                                      key=f"{kp}_mark")
        with id2:
            rep_floor = st.number_input("Repetition / Floor", min_value=1,
                                        value=int(inp.get("repetition_per_floor", 1)),
                                        step=1, key=f"{kp}_rep")
        with id3:
            n_floors = st.number_input("Number of Floors", min_value=1,
                                       value=int(inp.get("num_floors", 1)),
                                       step=1, key=f"{kp}_nfl")
        total_rep = rep_floor * n_floors
        st.markdown(f"<div class='info-box'>Total Repetition = <b>{total_rep}</b></div>", unsafe_allow_html=True)

        # ── Geometry ──────────────────────────────────────────────────
        st.markdown("<div class='section-header'>📐 Beam Dimensions</div>", unsafe_allow_html=True)
        g1, g2, g3, g4 = st.columns(4)
        with g1:
            b_length = st.number_input("Length (mm)", min_value=100,
                                       value=int(inp.get("beam_length_mm", 5000)),
                                       step=100, key=f"{kp}_len")
        with g2:
            b_width = st.number_input("Width (mm)", min_value=100,
                                      value=int(inp.get("beam_width_mm", 300)),
                                      step=25, key=f"{kp}_wid")
        with g3:
            b_depth = st.number_input("Depth (mm)", min_value=100,
                                      value=int(inp.get("beam_depth_mm", 450)),
                                      step=25, key=f"{kp}_dep")
        with g4:
            b_cover = st.number_input("Clear Cover (mm)", min_value=0,
                                      value=int(inp.get("clear_cover_mm", 25)),
                                      step=5, key=f"{kp}_cov")

        # ── Lap multipliers ───────────────────────────────────────────
        lp1, lp2 = st.columns(2)
        with lp1:
            vert_lap = st.number_input("Vert Lap Mult (×D)", min_value=1,
                                       value=int(inp.get("vertical_lap_multiplier", 50)),
                                       step=1, key=f"{kp}_vlap")
        with lp2:
            stirrup_lap = st.number_input("Stirrup Lap Mult (×D)", min_value=1,
                                          value=int(inp.get("stirrup_lap_multiplier", 9)),
                                          step=1, key=f"{kp}_slap")

        # ── Main bars (Top and Bottom) ────────────────────────────────
        st.markdown("<div class='section-header'>🔩 Main Longitudinal Bars</div>", unsafe_allow_html=True)
        
        tc1, tc2 = st.columns(2)
        with tc1:
            top_n = st.number_input("Top Bars (Total)", min_value=0,
                                    value=int(inp.get("top_num_bars", 2)),
                                    step=1, key=f"{kp}_top_n")
        with tc2:
            saved_top_dia = inp.get("top_diameter_mm", 16)
            top_dia_idx = DIAMETER_OPTIONS.index(saved_top_dia) if saved_top_dia in DIAMETER_OPTIONS else 3
            top_dia = st.selectbox("Top Bar Dia (mm)", DIAMETER_OPTIONS, index=top_dia_idx,
                                   key=f"{kp}_top_dia")

        bc1, bc2 = st.columns(2)
        with bc1:
            bot_n = st.number_input("Bottom Bars (Total)", min_value=0,
                                    value=int(inp.get("bottom_num_bars", 3)),
                                    step=1, key=f"{kp}_bot_n")
        with bc2:
            saved_bot_dia = inp.get("bottom_diameter_mm", 16)
            bot_dia_idx = DIAMETER_OPTIONS.index(saved_bot_dia) if saved_bot_dia in DIAMETER_OPTIONS else 3
            bot_dia = st.selectbox("Bottom Bar Dia (mm)", DIAMETER_OPTIONS, index=bot_dia_idx,
                                   key=f"{kp}_bot_dia")

        # Main bar preview
        top_len_preview = b_length + 2 * vert_lap * top_dia
        bot_len_preview = b_length + 2 * vert_lap * bot_dia
        st.markdown(f"<div class='info-box'>Top cut length = {b_length} + 2×{vert_lap}×{top_dia} = <b>{top_len_preview:,.0f} mm</b><br>"
                    f"Bottom cut length = {b_length} + 2×{vert_lap}×{bot_dia} = <b>{bot_len_preview:,.0f} mm</b></div>", unsafe_allow_html=True)

        # ── Additional bars ───────────────────────────────────────────
        st.markdown("<div class='section-header'>➕ Additional / Support Bars</div>", unsafe_allow_html=True)
        add_cfg = inp.get("additional_bars", {})
        add_out = {}

        def _render_addl_group(loc_key, label_prefix):
            raw = add_cfg.get(loc_key, [])
            items_list = [raw] if isinstance(raw, dict) and raw.get("enabled") else (raw if isinstance(raw, list) else [])
            
            en = st.checkbox(f"Enable {label_prefix} Bars", value=(len(items_list) > 0), key=f"{kp}_{loc_key}_en")
            out_list = []
            if en:
                num_groups = st.number_input(f"Number of {label_prefix} Groups", min_value=1, value=max(1, len(items_list)), step=1, key=f"{kp}_{loc_key}_ng")
                for i in range(num_groups):
                    grp_data = items_list[i] if i < len(items_list) else {"group_name": f"Group {i+1}", "num_bars": 1, "diameter_mm": 12}
                    st.markdown(f"**Group {i+1}**")
                    g_name = st.text_input(f"Group Name (optional)", value=grp_data.get("group_name", f"Group {i+1}"), key=f"{kp}_{loc_key}_gnm_{i}")
                    c1, c2 = st.columns(2)
                    with c1:
                        g_n = st.number_input(f"Bars", min_value=1, value=int(grp_data.get("num_bars", 1)), step=1, key=f"{kp}_{loc_key}_gn_{i}")
                    with c2:
                        d_saved = grp_data.get("diameter_mm", 12)
                        d_idx = DIAMETER_OPTIONS.index(d_saved) if d_saved in DIAMETER_OPTIONS else 2
                        g_d = st.selectbox(f"Dia (mm)", DIAMETER_OPTIONS, index=d_idx, key=f"{kp}_{loc_key}_gd_{i}")
                    
                    # Length Mode fields
                    mode_saved = grp_data.get("length_mode", "default")
                    mode_val = "Specified Length" if mode_saved == "specified" else "Default / Percentage"
                    mode_opts = ["Default / Percentage", "Specified Length"]
                    l_mode = st.selectbox("Length Mode", mode_opts, index=mode_opts.index(mode_val), key=f"{kp}_{loc_key}_lm_{i}")
                    
                    pct, spec = None, None
                    if l_mode == "Default / Percentage":
                        def_pct = 0.70 if loc_key == "bottom_middle" else 0.30
                        saved_pct = float(grp_data.get("percentage") if grp_data.get("percentage") is not None else def_pct)
                        pct = st.number_input("Percentage of Beam Length", min_value=0.01, max_value=2.00, value=saved_pct, step=0.01, key=f"{kp}_{loc_key}_pct_{i}")
                    else:
                        saved_spec = float(grp_data.get("specified_length_mm") or 0.0)
                        spec = st.number_input("Specified Base Length (mm)", min_value=0.0, value=saved_spec, step=100.0, key=f"{kp}_{loc_key}_spec_{i}")
                    
                    out_list.append({
                        "group_name": g_name.strip(),
                        "num_bars": g_n,
                        "diameter_mm": g_d,
                        "length_mode": "specified" if l_mode == "Specified Length" else "default",
                        "percentage": pct,
                        "specified_length_mm": spec
                    })
            return out_list

        ad1, ad2, ad3 = st.columns(3)
        with ad1:
            add_out["top_left"] = _render_addl_group("top_left", "Additional Top Left")
        with ad2:
            add_out["top_right"] = _render_addl_group("top_right", "Additional Top Right")
        with ad3:
            add_out["bottom_middle"] = _render_addl_group("bottom_middle", "Additional Bottom Mid")

        # ── Stirrups ──────────────────────────────────────────────────
        st.markdown("<div class='section-header'>🔗 Stirrups</div>", unsafe_allow_html=True)
        st_cfg_sup = inp.get("stirrup_support", {"diameter_mm": 8, "spacing_mm": 100})
        st_cfg_span = inp.get("stirrup_span", {"diameter_mm": 8, "spacing_mm": 150})

        st1, st2, st3, st4 = st.columns(4)
        saved_sup_dia = st_cfg_sup.get("diameter_mm", 8)
        sup_dia_idx = DIAMETER_OPTIONS.index(saved_sup_dia) if saved_sup_dia in DIAMETER_OPTIONS else 1
        saved_span_dia = st_cfg_span.get("diameter_mm", 8)
        span_dia_idx = DIAMETER_OPTIONS.index(saved_span_dia) if saved_span_dia in DIAMETER_OPTIONS else 1
        with st1:
            sup_dia = st.selectbox("Support Stirrup Dia", DIAMETER_OPTIONS, index=sup_dia_idx,
                                   key=f"{kp}_sup_dia")
        with st2:
            sup_sp = st.number_input("Support Spacing (mm)", min_value=50,
                                     value=int(st_cfg_sup.get("spacing_mm", 100)),
                                     step=25, key=f"{kp}_sup_sp")
        with st3:
            span_dia = st.selectbox("Span Stirrup Dia", DIAMETER_OPTIONS, index=span_dia_idx,
                                    key=f"{kp}_span_dia")
        with st4:
            span_sp = st.number_input("Span Spacing (mm)", min_value=50,
                                      value=int(st_cfg_span.get("spacing_mm", 150)),
                                      step=25, key=f"{kp}_span_sp")

        # ── RMC ───────────────────────────────────────────────────────
        st.markdown("<div class='section-header'>🧱 RMC Settings</div>", unsafe_allow_html=True)
        b_rmc_c1, b_rmc_c2 = st.columns(2)
        with b_rmc_c1:
            rmc_en = st.checkbox("Enable RMC Calculation", value=inp.get("rmc_enabled", True),
                                 key=f"{kp}_rmc")
        with b_rmc_c2:
            saved_b_conc = inp.get("concrete_grade") or edit_rec.get("concrete_grade") or "M30"
            b_conc_idx = CONCRETE_GRADE_OPTIONS.index(saved_b_conc) if saved_b_conc in CONCRETE_GRADE_OPTIONS else CONCRETE_GRADE_OPTIONS.index("M30")
            conc_grade = st.selectbox("Concrete Grade", CONCRETE_GRADE_OPTIONS, index=b_conc_idx, key=f"{kp}_conc")
        if rmc_en:
            rmc_preview = (b_length * b_width * b_depth / 1e9) * total_rep
            st.markdown(
                f"<div class='info-box'>RMC = {b_length}×{b_width}×{b_depth} mm × {total_rep} rep = "
                f"<b>{rmc_preview:.4f} m³</b></div>", unsafe_allow_html=True)

        # ── Buttons ───────────────────────────────────────────────────
        st.markdown("---")
        btn1, btn2 = st.columns(2)
        with btn1:
            btn_label = f"✅ Update {type_label}" if is_editing else f"✅ Calculate & Save {type_label}"
            calc_btn = st.button(btn_label, key=f"{kp}_calc", type="primary")
        with btn2:
            clear_lbl = "❌ Cancel Edit" if is_editing else "🔄 Clear Form"
            clear_btn = st.button(clear_lbl, key=f"{kp}_clear")

        if clear_btn:
            if is_editing:
                st.session_state[editing_key] = None
            clear_widget_state(f"{kp}_")
            st.rerun()

        if calc_btn:
            errors = []
            if not beam_mark.strip():
                errors.append("Beam mark cannot be empty.")
            # Duplicate check within same type
            edit_idx = st.session_state.get(editing_key)
            for i, b in enumerate(items):
                if is_editing and i == edit_idx:
                    continue
                if b.get("beam_type") == beam_type and b["beam_mark"] == beam_mark.strip():
                    errors.append(f"Beam mark '{beam_mark}' already exists for {type_label}.")
                    break
            if b_length <= 0:
                errors.append("Beam length must be > 0.")
            if b_width <= 0:
                errors.append("Beam width must be > 0.")
            if b_depth <= 0:
                errors.append("Beam depth must be > 0.")
            half_min = min(b_width, b_depth) / 2
            if b_cover >= half_min:
                errors.append(f"Clear cover ({b_cover}) must be < half of min(width,depth) = {half_min:.0f}.")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                assembled_inp = {
                    "beam_length_mm": b_length,
                    "beam_width_mm": b_width,
                    "beam_depth_mm": b_depth,
                    "clear_cover_mm": b_cover,
                    "repetition_per_floor": rep_floor,
                    "num_floors": n_floors,
                    "concrete_grade": conc_grade,
                    "steel_grade": "",
                    "vertical_lap_multiplier": vert_lap,
                    "stirrup_lap_multiplier": stirrup_lap,
                    "top_num_bars": top_n,
                    "top_diameter_mm": top_dia,
                    "bottom_num_bars": bot_n,
                    "bottom_diameter_mm": bot_dia,
                    "additional_bars": add_out,
                    "stirrup_support": {"diameter_mm": sup_dia, "spacing_mm": sup_sp},
                    "stirrup_span": {"diameter_mm": span_dia, "spacing_mm": span_sp},
                    "rmc_enabled": rmc_en,
                }
                record = {
                    "beam_mark": beam_mark.strip(),
                    "beam_type": beam_type,
                    "inputs": assembled_inp,
                }
                try:
                    result = calculate_beam_item(record)
                    if is_editing:
                        items[edit_idx] = result
                        st.session_state[editing_key] = None
                        st.success(f"✅ {type_label} **{beam_mark}** updated!")
                    else:
                        items.append(result)
                        st.success(f"✅ {type_label} **{beam_mark}** saved!")
                    clear_widget_state(f"{kp}_")
                    auto_save_if_active()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Calculation error: {e}")


# ── Per-type section ──────────────────────────────────────────────────────────

def _render_beam_type_section(beam_type: str, emoji: str):
    """Full section for one beam type."""
    items = st.session_state.beams_list
    editing_key = f"editing_{beam_type}_beam_index"
    type_label = beam_type.capitalize() + " Beam"

    _render_saved_beam_list(items, beam_type, editing_key)
    st.markdown("---")
    _render_beam_form(items, beam_type, editing_key)
    _render_beam_analysis(items, type_filter=beam_type)


# ── Main page entry ───────────────────────────────────────────────────────────

def render_beam_page():
    """Entry point called by core/router.py."""
    st.markdown("## 🔨 Beams")

    st.markdown("<div class='section-header'>🔧 Beam Type Selection</div>", unsafe_allow_html=True)
    reg_en = st.toggle("🔨 Enable Regular Beam Calculation",
                        value=st.session_state.get("beam_regular_enabled", True),
                        key="beam_regular_enabled")
    pli_en = st.toggle("🧱 Enable Plinth Beam Calculation",
                        value=st.session_state.get("beam_plinth_enabled", False),
                        key="beam_plinth_enabled")
    tie_en = st.toggle("🔗 Enable Tie Beam Calculation",
                        value=st.session_state.get("beam_tie_enabled", False),
                        key="beam_tie_enabled")

    if not reg_en and not pli_en and not tie_en:
        st.info("Enable at least one beam type above to begin.")
        return

    if reg_en:
        st.markdown("---")
        st.markdown("### 🔨 Regular Beams")
        _render_beam_type_section("regular", "🔨")

    if pli_en:
        st.markdown("---")
        st.markdown("### 🧱 Plinth Beams")
        _render_beam_type_section("plinth", "🧱")

    if tie_en:
        st.markdown("---")
        st.markdown("### 🔗 Tie Beams")
        _render_beam_type_section("tie", "🔗")

    render_module_summary_section("beam", "beams_list")
