"""
ui.py – Streamlit UI for the Slab module.

Responsibilities:
  - Render input form (geometry, reinforcement, chairs, RMC)
  - Manage saved-slab list with Edit / Duplicate / Delete actions
  - Render per-slab analysis (BBS table, diameter chart)
  - Persist data into st.session_state.slabs
  - Call auto_save_if_active() after mutations

CSS / theming: inherited from app.py. No custom styles added here.
"""

import math
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from common.tmt import DIAMETER_OPTIONS, CONCRETE_GRADE_OPTIONS
from common.delete_confirm import confirm_delete_dialog
from core.project_manager import auto_save_if_active
from modules.slab.models import get_default_slab
from modules.slab.calculator import calculate_slab_item
from common.edit_state import enter_edit_mode, clear_widget_state
from core.summary_ui import render_module_summary_section


# ── Helpers ──────────────────────────────────────────────────────────────────

def _rebar_group_inputs(
    key_prefix: str,
    label: str,
    saved: dict,
    default_dia: int = 10,
    default_spacing: int = 150,
) -> dict:
    """Render inputs for one rebar group; return the group dict."""
    enabled = st.checkbox(
        f"Enable {label}",
        value=saved.get("enabled", False),
        key=f"{key_prefix}_en",
    )
    if not enabled:
        return {"enabled": False}

    c1, c2 = st.columns(2)
    saved_dia = saved.get("diameter_mm", default_dia)
    dia_idx = DIAMETER_OPTIONS.index(saved_dia) if saved_dia in DIAMETER_OPTIONS else 2
    with c1:
        diameter = st.selectbox(
            "Diameter (mm)",
            DIAMETER_OPTIONS,
            index=dia_idx,
            key=f"{key_prefix}_dia",
        )
        spacing = st.number_input(
            "C/C Spacing (mm)",
            min_value=50,
            max_value=500,
            value=int(saved.get("spacing_mm", default_spacing)),
            step=25,
            key=f"{key_prefix}_sp",
        )
    with c2:
        curtailed = st.checkbox(
            "Curtailed Bars",
            value=saved.get("curtailed", False),
            key=f"{key_prefix}_curt",
        )
        if curtailed:
            leave_len = st.number_input(
                "Leave Length each side (mm)",
                min_value=0,
                value=int(saved.get("leave_length_mm", 500)),
                step=50,
                key=f"{key_prefix}_leave",
            )
            saved_cdia = saved.get("curtailed_diameter_mm", diameter)
            cdia_idx = DIAMETER_OPTIONS.index(saved_cdia) if saved_cdia in DIAMETER_OPTIONS else dia_idx
            curtailed_dia = st.selectbox(
                "Curtailed Bar Diameter (mm)",
                DIAMETER_OPTIONS,
                index=cdia_idx,
                key=f"{key_prefix}_cdia",
            )
        else:
            leave_len = saved.get("leave_length_mm", 500)
            curtailed_dia = diameter

    return {
        "enabled": True,
        "diameter_mm": diameter,
        "spacing_mm": spacing,
        "curtailed": curtailed,
        "leave_length_mm": int(leave_len),
        "curtailed_diameter_mm": curtailed_dia,
    }


# ── Input form ───────────────────────────────────────────────────────────────

def _render_input_form(edit_rec: dict) -> dict:
    """Render all slab inputs and return the assembled inputs dict."""
    inp = edit_rec.get("inputs", get_default_slab()["inputs"])

    st.markdown("<div class='section-header'>🔖 Basic Information</div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        slab_mark = st.text_input(
            "Slab Mark",
            value=edit_rec.get("slab_mark", "S-1"),
            key="sl_mark",
        )
    with c2:
        st.markdown("<div class='info-box'>Unit: mm for all dimensions · m for lengths · kg for steel</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-header'>📐 Slab Dimensions</div>", unsafe_allow_html=True)
    g1, g2, g3 = st.columns(3)
    with g1:
        length_mm = st.number_input("Slab Length (mm)", min_value=100.0, value=float(inp.get("length_mm", 5000)), step=100.0, key="sl_len")
    with g2:
        breadth_mm = st.number_input("Slab Breadth (mm)", min_value=100.0, value=float(inp.get("breadth_mm", 4000)), step=100.0, key="sl_brd")
    with g3:
        depth_mm = st.number_input("Slab Depth / Thickness (mm)", min_value=50.0, value=float(inp.get("depth_mm", 150)), step=10.0, key="sl_dep")

    long_span = max(length_mm, breadth_mm)
    short_span = min(length_mm, breadth_mm)
    area_m2 = (length_mm / 1000) * (breadth_mm / 1000)
    st.markdown(
        f"<div class='info-box'>Long span = <b>{long_span:.0f} mm</b> · Short span = <b>{short_span:.0f} mm</b> · Area = <b>{area_m2:.3f} m²</b></div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div class='section-header'>📏 Cover & Bar-Length Rule</div>", unsafe_allow_html=True)
    cv1, cv2 = st.columns(2)
    with cv1:
        clear_cover_mm = st.number_input("Clear Cover (mm)", min_value=0.0, value=float(inp.get("clear_cover_mm", 25)), step=5.0, key="sl_cov")
    with cv2:
        use_full = st.radio(
            "Use full slab dimension for bar length?",
            options=["Yes", "No"],
            index=0 if inp.get("use_full_dimension", True) else 1,
            horizontal=True,
            key="sl_full_dim",
        )
        use_full_bool = (use_full == "Yes")
    
    if not use_full_bool:
        long_eff = length_mm - 2 * clear_cover_mm
        short_eff = breadth_mm - 2 * clear_cover_mm
        st.markdown(
            f"<div class='info-box'>Effective lengths: Long bar = <b>{long_eff:.0f} mm</b> · Short bar = <b>{short_eff:.0f} mm</b></div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='section-header'>🔁 Repetition</div>", unsafe_allow_html=True)
    r1, r2 = st.columns(2)
    with r1:
        rep_floor = st.number_input("Repetition per Floor", min_value=1, value=int(inp.get("repetition_per_floor", 1)), step=1, key="sl_rep_fl")
    with r2:
        floor_mult = st.number_input("Floor Multiplier", min_value=1, value=int(inp.get("floor_multiplier", 1)), step=1, key="sl_fl_mult")
    total_rep = rep_floor * floor_mult
    st.markdown(f"<div class='info-box'>Total repetition = <b>{total_rep}</b></div>", unsafe_allow_html=True)

    # ── Reinforcement categories ─────────────────────────────────────────────
    st.markdown("<div class='section-header'>🔩 Reinforcement</div>", unsafe_allow_html=True)

    rebar_tabs = st.tabs([
        "⬇️ Bottom Long Span",
        "↕️ Bottom Short Span",
        "⬆️ Top Long Span",
        "↕️ Top Short Span",
    ])
    rebar_keys = ["bottom_long", "bottom_short", "top_long", "top_short"]
    rebar_labels = [
        "Bottom Long Span Bars",
        "Bottom Short Span Bars",
        "Top Long Span Bars",
        "Top Short Span Bars",
    ]
    rebar_defaults = [True, True, True, True]
    rebar_dias = [10, 10, 10, 10]
    rebar_spacings = [150, 150, 150, 150]

    rebar_results = {}
    for tab, key, label, default_en, ddia, dsp in zip(
        rebar_tabs, rebar_keys, rebar_labels, rebar_defaults, rebar_dias, rebar_spacings
    ):
        with tab:
            saved_grp = inp.get(key, {"enabled": default_en})
            rebar_results[key] = _rebar_group_inputs(
                key_prefix=f"sl_{key}",
                label=label,
                saved=saved_grp,
                default_dia=ddia,
                default_spacing=dsp,
            )

    # ── Chair ────────────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>🪑 Chair Settings</div>", unsafe_allow_html=True)
    chair_en = st.checkbox("Enable Chair Calculation", value=inp.get("chair_enabled", True), key="sl_chair_en")
    if chair_en:
        ch1, ch2 = st.columns(2)
        with ch1:
            saved_chdia = inp.get("chair_diameter_mm", 8)
            chdia_idx = DIAMETER_OPTIONS.index(saved_chdia) if saved_chdia in DIAMETER_OPTIONS else 1
            chair_dia = st.selectbox("Chair Diameter (mm)", DIAMETER_OPTIONS, index=chdia_idx, key="sl_chair_dia")
            chair_density = st.number_input("Chair Density (per m²)", min_value=0.1, value=float(inp.get("chair_density_per_m2", 1.0)), step=0.5, key="sl_chair_dens")
        with ch2:
            chair_leg = st.number_input("Chair Leg Length (mm)", min_value=0, value=int(inp.get("chair_leg_length_mm", 50)), step=10, key="sl_chair_leg")
            chair_top = st.number_input("Chair Top Length (mm)", min_value=0, value=int(inp.get("chair_top_length_mm", 100)), step=10, key="sl_chair_top")
        auto_chair_len = depth_mm + 2 * chair_leg + chair_top
        st.markdown(f"<div class='info-box'>Chair cutting length = {depth_mm:.0f} + 2×{chair_leg} + {chair_top} = <b>{auto_chair_len:.0f} mm</b></div>", unsafe_allow_html=True)
    else:
        chair_dia = inp.get("chair_diameter_mm", 8)
        chair_density = inp.get("chair_density_per_m2", 1.0)
        chair_leg = inp.get("chair_leg_length_mm", 50)
        chair_top = inp.get("chair_top_length_mm", 100)

    # ── RMC ──────────────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>🧱 RMC (Concrete) Settings</div>", unsafe_allow_html=True)
    rmc_c1, rmc_c2 = st.columns(2)
    with rmc_c1:
        rmc_en = st.checkbox("Enable RMC Calculation", value=inp.get("rmc_enabled", True), key="sl_rmc_en")
    with rmc_c2:
        saved_sl_conc = inp.get("concrete_grade") or edit_rec.get("concrete_grade") or "M30"
        sl_conc_idx = CONCRETE_GRADE_OPTIONS.index(saved_sl_conc) if saved_sl_conc in CONCRETE_GRADE_OPTIONS else CONCRETE_GRADE_OPTIONS.index("M30")
        concrete_grade = st.selectbox("Concrete Grade", CONCRETE_GRADE_OPTIONS, index=sl_conc_idx, key="sl_conc")
    if rmc_en:
        rmc_per_slab = (length_mm / 1000) * (breadth_mm / 1000) * (depth_mm / 1000)
        total_rmc = rmc_per_slab * total_rep
        st.markdown(
            f"<div class='info-box'>RMC per slab = <b>{rmc_per_slab:.4f} m³</b> · Total RMC = <b>{total_rmc:.4f} m³</b></div>",
            unsafe_allow_html=True,
        )

    # ── Assemble inputs dict ─────────────────────────────────────────────────
    assembled_inputs = {
        "length_mm": length_mm,
        "breadth_mm": breadth_mm,
        "depth_mm": depth_mm,
        "clear_cover_mm": clear_cover_mm,
        "use_full_dimension": use_full_bool,
        "repetition_per_floor": rep_floor,
        "floor_multiplier": floor_mult,
        "bottom_long": rebar_results["bottom_long"],
        "bottom_short": rebar_results["bottom_short"],
        "top_long": rebar_results["top_long"],
        "top_short": rebar_results["top_short"],
        "chair_enabled": chair_en,
        "chair_diameter_mm": chair_dia,
        "chair_density_per_m2": chair_density,
        "chair_leg_length_mm": chair_leg,
        "chair_top_length_mm": chair_top,
        "rmc_enabled": rmc_en,
        "concrete_grade": concrete_grade,
    }
    return slab_mark, assembled_inputs


# ── Analysis rendering ───────────────────────────────────────────────────────

def _render_slab_analysis(slabs: list):
    st.markdown("## 🔍 Individual Slab Analysis")
    for slab in slabs:
        mark = slab.get("slab_mark", "")
        inp = slab.get("inputs", {})
        total_rep = slab.get("total_repetition", 1)
        with st.expander(f"📊 {mark}  ·  {inp.get('length_mm', 0):.0f}×{inp.get('breadth_mm', 0):.0f}×{inp.get('depth_mm', 0):.0f} mm  ·  ×{total_rep}", expanded=False):

            # Summary metrics
            m_cols = st.columns(5)
            metric_data = [
                ("Area m²", f"{slab.get('area_m2', 0):.3f}"),
                ("Long Bar mm", f"{slab.get('long_bar_len_mm', 0):.0f}"),
                ("Short Bar mm", f"{slab.get('short_bar_len_mm', 0):.0f}"),
                ("Total Steel kg", f"{slab.get('total_steel_kg', 0):.2f}"),
                ("Total RMC m³", f"{slab.get('total_rmc_m3', 0):.4f}"),
            ]
            for col, (lbl, val) in zip(m_cols, metric_data):
                with col:
                    st.markdown(
                        f"<div class='metric-card'><div class='metric-value'>{val}</div>"
                        f"<div class='metric-label'>{lbl}</div></div>",
                        unsafe_allow_html=True,
                    )

            bbs_rows = slab.get("bbs_rows", [])
            bbs_df = pd.DataFrame(bbs_rows) if bbs_rows else pd.DataFrame()

            tab_bbs, tab_dia = st.tabs(["📋 BBS Table", "📊 Diameter Summary"])

            with tab_bbs:
                if not bbs_df.empty:
                    display_cols = [c for c in [
                        "component", "bar_type", "diameter_mm", "spacing_mm",
                        "qty_per_slab", "total_repetition", "total_qty",
                        "cutting_length_mm", "total_length_m",
                        "unit_weight_kg_m", "total_weight_kg",
                    ] if c in bbs_df.columns]
                    st.dataframe(bbs_df[display_cols], use_container_width=True, hide_index=True)
                else:
                    st.info("No BBS rows – enable at least one reinforcement group.")

            with tab_dia:
                if not bbs_df.empty and "diameter_mm" in bbs_df.columns:
                    dia_sum = (
                        bbs_df.groupby("diameter_mm")["total_weight_kg"]
                        .sum()
                        .reset_index()
                        .rename(columns={"diameter_mm": "Diameter (mm)", "total_weight_kg": "Total Weight (kg)"})
                    )
                    st.dataframe(dia_sum, use_container_width=True, hide_index=True)

                    fig, ax = plt.subplots(figsize=(6, 3), facecolor="#1a1a2e")
                    ax.set_facecolor("#0f0f23")
                    colors = ["#00d4ff", "#7b2ff7", "#ff6b6b", "#81c784", "#ffaa00"]
                    bars_chart = ax.bar(
                        [f"T{d}mm" for d in dia_sum["Diameter (mm)"]],
                        dia_sum["Total Weight (kg)"],
                        color=colors[: len(dia_sum)],
                    )
                    ax.set_title("Steel by Diameter", color="#ffffff", fontsize=10)
                    ax.tick_params(colors="#aaaacc", labelsize=8)
                    ax.set_ylabel("Weight (kg)", color="#aaaacc", fontsize=8)
                    for spine in ax.spines.values():
                        spine.set_edgecolor("#333366")
                    for b, v in zip(bars_chart, dia_sum["Total Weight (kg)"]):
                        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.2,
                                f"{v:.1f}", ha="center", va="bottom", fontsize=7, color="#ffffff")
                    plt.tight_layout()
                    st.pyplot(fig, use_container_width=True)
                    plt.close(fig)
                else:
                    st.info("No diameter data available.")

def _render_analysis(b: dict) -> None:
    st.markdown("### 📊 Slab Analysis")
    bbs = b.get("bbs_rows", [])
    if bbs:
        df = pd.DataFrame(bbs)
        show_cols = ["layer", "diameter_mm", "cutting_length_mm", "qty_per_slab", "total_qty", "total_weight_kg"]
        disp_df = df[[c for c in show_cols if c in df.columns]].copy()
        disp_df.columns = ["Layer", "Dia (mm)", "Cut Len (mm)", "Qty/Slab", "Total Qty", "Weight (kg)"]
        st.dataframe(disp_df, use_container_width=True, hide_index=True)
    else:
        st.info("No BBS data generated.")

# ── State Hydration ─────────────────────────────────────────────────────────────

def build_slab_edit_mapping(record: dict) -> dict:
    inp = record.get("inputs", {})
    mapping = {
        "sl_mark": record.get("slab_mark", ""),
        "sl_len": float(inp.get("length_mm", 5000)),
        "sl_brd": float(inp.get("breadth_mm", 4000)),
        "sl_dep": float(inp.get("depth_mm", 150)),
        "sl_cov": float(inp.get("clear_cover_mm", 25)),
        "sl_full_dim": "Yes" if inp.get("use_full_dimension", True) else "No",
        "sl_rep_fl": int(inp.get("repetition_per_floor", 1)),
        "sl_fl_mult": int(inp.get("floor_multiplier", 1)),
    }
    
    layer_configs = [
        ("bot_long", "bottom_long_span"),
        ("bot_short", "bottom_short_span"),
        ("top_long", "top_long_span"),
        ("top_short", "top_short_span")
    ]
    for pfx, key in layer_configs:
        z = inp.get(key, {})
        mapping[f"{pfx}_en"] = z.get("enabled", False)
        mapping[f"{pfx}_dia"] = z.get("diameter_mm", 10)
        mapping[f"{pfx}_sp"] = z.get("spacing_mm", 150)
        mapping[f"{pfx}_curt"] = z.get("curtailed", False)
        mapping[f"{pfx}_leave"] = float(z.get("leave_length_ratio", 0.15))
        mapping[f"{pfx}_cdia"] = z.get("curtailed_diameter_mm", 10)
        
    mapping["sl_chair_en"] = inp.get("chair_enabled", True)
    mapping["sl_chair_dia"] = inp.get("chair_diameter_mm", 12)
    mapping["sl_chair_dens"] = float(inp.get("chair_density_per_m2", 1.0))
    mapping["sl_chair_leg"] = int(inp.get("chair_leg_length_mm", 50))
    mapping["sl_chair_top"] = int(inp.get("chair_top_length_mm", 100))
    mapping["sl_rmc_en"] = inp.get("rmc_enabled", True)
    mapping["sl_conc"] = inp.get("concrete_grade") or record.get("concrete_grade") or "M30"
    
    return mapping


# ── Main page ─────────────────────────────────────────────────────────────────

def render_slab_page():
    """Entry point called by core/router.py."""
    st.markdown("## 🏢 Slab Module")

    # ── Saved slabs list ──────────────────────────────────────────────────────
    if st.session_state.slabs:
        st.markdown("### 📦 Saved Slabs")
        summary_rows = []
        for s in st.session_state.slabs:
            inp = s.get("inputs", {})
            summary_rows.append({
                "Slab Mark": s.get("slab_mark", ""),
                "L (mm)": inp.get("length_mm", 0),
                "B (mm)": inp.get("breadth_mm", 0),
                "D (mm)": inp.get("depth_mm", 0),
                "Rep/Floor": inp.get("repetition_per_floor", 1),
                "Floor Mult": inp.get("floor_multiplier", 1),
                "Total Rep": s.get("total_repetition", 1),
                "Steel (kg)": round(s.get("total_steel_kg", 0), 2),
                "RMC (m³)": round(s.get("total_rmc_m3", 0), 4),
            })
        st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

        col_manage, col_reset = st.columns([3, 1])
        with col_manage:
            marks = [s["slab_mark"] for s in st.session_state.slabs]
            sel_mark = st.selectbox("Select Slab to Manage", marks, key="sl_manage_mark")
            sel_idx = marks.index(sel_mark)
            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("✏️ Edit", key="sl_btn_edit", use_container_width=True):
                    mapping = build_slab_edit_mapping(st.session_state.slabs[sel_idx])
                    st.session_state.editing_slab_index = sel_idx
                    from common.edit_state import hydrate_widget_state
                    hydrate_widget_state(mapping)
                    st.rerun()
            with c2:
                if st.button("📄 Duplicate", key="sl_btn_dup", use_container_width=True):
                    dup = dict(st.session_state.slabs[sel_idx])
                    dup["slab_mark"] = dup["slab_mark"] + "_Copy"
                    st.session_state.slabs.append(dup)
                    auto_save_if_active()
                    st.success(f"Duplicated as {dup['slab_mark']}")
                    st.rerun()
            with c3:
                if st.button("🗑️ Delete", key="sl_btn_del", use_container_width=True):
                    def _do_delete_slab():
                        edit_idx = st.session_state.get("editing_slab_index")
                        if edit_idx == sel_idx:
                            st.session_state.editing_slab_index = None
                        elif edit_idx is not None and edit_idx > sel_idx:
                            st.session_state.editing_slab_index -= 1
                        st.session_state.slabs.pop(sel_idx)
                        auto_save_if_active()
                        st.success(f"Deleted: {sel_mark}")

                    confirm_delete_dialog(
                        item_label=f"Slab '{sel_mark}'",
                        required_phrase="Delete",
                        on_confirm=_do_delete_slab,
                        key_prefix="del_slab_item",
                    )
        with col_reset:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("⚠️ Delete All Slabs", key="sl_btn_reset"):
                def _do_reset_slab():
                    st.session_state.slabs = []
                    st.session_state.editing_slab_index = None
                    auto_save_if_active()

                confirm_delete_dialog(
                    item_label="ALL saved Slabs",
                    required_phrase="Delete All",
                    on_confirm=_do_reset_slab,
                    key_prefix="del_slab_all",
                )
    else:
        st.info("No slabs saved yet. Use the form below to add your first slab.")

    st.markdown("---")

    # ── Input / Edit form ────────────────────────────────────────────────────
    is_editing = st.session_state.get("editing_slab_index") is not None
    if is_editing:
        idx = st.session_state.editing_slab_index
        edit_rec = st.session_state.slabs[idx] if idx < len(st.session_state.slabs) else get_default_slab()
    else:
        edit_rec = get_default_slab()

    expander_title = (
        f"✏️ Edit Slab: {edit_rec.get('slab_mark', '')}"
        if is_editing
        else "➕ Add New Slab"
    )

    with st.expander(expander_title, expanded=True):
        slab_mark, assembled_inputs = _render_input_form(edit_rec)

        st.markdown("---")
        col_calc, col_clear = st.columns(2)
        with col_calc:
            btn_label = "✅ Update Slab" if is_editing else "✅ Calculate & Save Slab"
            calc_btn = st.button(btn_label, key="sl_calc_btn", type="primary")
        with col_clear:
            clear_lbl = "❌ Cancel Edit" if is_editing else "🔄 Clear Form"
            clear_btn = st.button(clear_lbl, key="sl_clear_btn")

        if clear_btn:
            if is_editing:
                st.session_state.editing_slab_index = None
            from common.edit_state import clear_widget_state
            clear_widget_state("sl_")
            clear_widget_state("bot_")
            clear_widget_state("top_")
            st.rerun()

        if calc_btn:
            errors = []

            if not slab_mark.strip():
                errors.append("Slab mark cannot be empty.")

            # Duplicate-mark check (excluding current if editing)
            edit_idx = st.session_state.get("editing_slab_index")
            for i, s in enumerate(st.session_state.slabs):
                if is_editing and i == edit_idx:
                    continue
                if s["slab_mark"] == slab_mark.strip():
                    errors.append(f"Slab mark '{slab_mark}' already exists. Choose a unique mark.")
                    break

            rebar_groups = ["bottom_long", "bottom_short", "top_long", "top_short"]
            if not any(assembled_inputs[g].get("enabled", False) for g in rebar_groups):
                errors.append("At least one reinforcement group must be enabled.")

            # Validate curtailed lengths
            for g in rebar_groups:
                grp = assembled_inputs[g]
                if grp.get("enabled") and grp.get("curtailed"):
                    is_long = "long" in g
                    dim = assembled_inputs["length_mm"] if is_long else assembled_inputs["breadth_mm"]
                    use_full = assembled_inputs["use_full_dimension"]
                    cov = assembled_inputs["clear_cover_mm"]
                    straight_len = dim if use_full else dim - 2 * cov
                    curt_len = straight_len - 2 * grp.get("leave_length_mm", 0)
                    if curt_len <= 0:
                        errors.append(
                            f"{g.replace('_', ' ').title()}: curtailed length is ≤ 0. "
                            f"Reduce leave length."
                        )

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                try:
                    record = {
                        "slab_mark": slab_mark.strip(),
                        "inputs": assembled_inputs,
                    }
                    result = calculate_slab_item(record)

                    if is_editing:
                        st.session_state.slabs[edit_idx] = result
                        st.session_state.editing_slab_index = None
                        st.success(f"✅ Slab **{slab_mark}** updated!")
                    else:
                        st.session_state.slabs.append(result)
                        st.success(f"✅ Slab **{slab_mark}** saved!")
                    from common.edit_state import clear_widget_state
                    clear_widget_state("sl_")
                    clear_widget_state("bot_")
                    clear_widget_state("top_")
                    auto_save_if_active()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Calculation error: {e}")

    # ── Analysis ──────────────────────────────────────────────────────────────
    if st.session_state.slabs:
        _render_slab_analysis(st.session_state.slabs)
        
    render_module_summary_section("slab", "slabs")
