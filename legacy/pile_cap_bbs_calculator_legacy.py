# ============================================================
# pile_cap_bbs_calculator.py — MAIN ENTRY POINT
# Run with:  streamlit run pile_cap_bbs_calculator.py
#
# This file contains ONLY the Streamlit UI layout.
# All calculation, geometry, plotting, and I/O logic lives in:
#
#   core/
#     constants.py      — TMT weights, diameter options, defaults
#     geometry.py       — polygon math, Shapely wrappers, SHAPELY_AVAILABLE
#     bbs_engine.py     — bar generation, binder, chair, BBS rows, summaries
#     plotting.py       — matplotlib pile cap visualisation
#
#   utils/
#     project_manager.py — JSON save/load, auto-save, recalculate on open
#     excel_export.py    — openpyxl BBS export (stable, sanitised)
# ============================================================

from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# ── Core calculation modules ─────────────────────────────────
from core.bbs_engine import (
    build_bbs_rows_from_bars,
    calculate_binder,
    calculate_chairs,
    calculate_pilecap_summary,
    calculate_project_summary,
    generate_horizontal_bars,
    generate_vertical_bars,
    group_bbs_rows,
)
from core.constants import DIAMETER_OPTIONS
from core.geometry import (
    SHAPELY_AVAILABLE,
    Polygon,
    calculate_polygon_area,
    calculate_polygon_perimeter,
    create_inner_polygon,
    validate_polygon,
)
from core.plotting import plot_polygon_with_bars

# ── Utility modules ───────────────────────────────────────────
from utils.excel_export import OPENPYXL_AVAILABLE, create_excel_export
from utils.project_manager import (
    PROJECTS_DIR,
    build_project_data,
    load_project_from_disk,
    recalculate_pilecap_from_inputs,
    safe_filename,
    save_project_to_disk,
)

# ============================================================
# PAGE CONFIG & CUSTOM CSS
# ============================================================

st.set_page_config(
    page_title="Pile Cap BBS Calculator",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.main {
    background: linear-gradient(135deg, #0a0a1a 0%, #0d1b2a 50%, #0a0a1a 100%);
}

.stApp {
    background: linear-gradient(135deg, #0a0a1a 0%, #0d1b2a 50%, #0a0a1a 100%);
}

h1 {
    background: linear-gradient(90deg, #00d4ff, #7b2ff7);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 700;
    font-size: 2.2rem !important;
}

h2 {
    color: #00d4ff !important;
    font-weight: 600;
    border-bottom: 1px solid #1a2a4a;
    padding-bottom: 6px;
}

h3 {
    color: #7bcfff !important;
    font-weight: 500;
}

.metric-card {
    background: linear-gradient(135deg, #1a1a3e, #0f1a2e);
    border: 1px solid #2a3a5e;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
    margin: 6px 0;
}

.metric-value {
    font-size: 1.6rem;
    font-weight: 700;
    color: #00d4ff;
}

.metric-label {
    font-size: 0.75rem;
    color: #8899bb;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.stButton > button {
    background: linear-gradient(90deg, #00d4ff, #7b2ff7);
    color: white;
    font-weight: 600;
    border: none;
    border-radius: 8px;
    padding: 0.5rem 1.5rem;
    transition: all 0.3s ease;
    width: 100%;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(0,212,255,0.4);
}

.danger-btn > button {
    background: linear-gradient(90deg, #ff4444, #cc2222) !important;
}

.success-banner {
    background: linear-gradient(90deg, #00c853, #00796b);
    border-radius: 8px;
    padding: 10px 16px;
    color: white;
    font-weight: 600;
    margin: 8px 0;
}

.section-header {
    background: linear-gradient(90deg, rgba(0,212,255,0.1), rgba(123,47,247,0.05));
    border-left: 3px solid #00d4ff;
    border-radius: 0 8px 8px 0;
    padding: 8px 14px;
    margin: 12px 0;
    color: #00d4ff;
    font-weight: 600;
    font-size: 0.95rem;
}

.stDataFrame {
    border-radius: 8px;
    overflow: hidden;
}

div[data-testid="stExpander"] {
    background: #0d1525;
    border: 1px solid #1a2a4a;
    border-radius: 10px;
    margin-bottom: 10px;
}

.stTabs [data-baseweb="tab-list"] {
    background: #0d1525;
    border-radius: 8px;
}

.stTabs [data-baseweb="tab"] {
    color: #8899bb;
    font-weight: 500;
}

.stTabs [aria-selected="true"] {
    color: #00d4ff !important;
    font-weight: 700;
}

.info-box {
    background: rgba(0,212,255,0.05);
    border: 1px solid rgba(0,212,255,0.2);
    border-radius: 8px;
    padding: 10px 14px;
    color: #aaccee;
    font-size: 0.85rem;
    margin: 6px 0;
}

.warning-box {
    background: rgba(255,170,0,0.08);
    border: 1px solid rgba(255,170,0,0.3);
    border-radius: 8px;
    padding: 10px 14px;
    color: #ffcc66;
    font-size: 0.85rem;
    margin: 6px 0;
}

/* ── Force all form labels white ── */
label, .stTextInput label, .stNumberInput label,
.stSelectbox label, .stTextArea label,
.stDateInput label, .stCheckbox label,
.stMultiSelect label, .stSlider label {
    color: #e0eaff !important;
    font-weight: 500 !important;
}

/* Selectbox selected value text */
[data-baseweb="select"] [data-testid="stMarkdownContainer"] p,
[data-baseweb="select"] span {
    color: #e0eaff !important;
}

/* Expander header text */
div[data-testid="stExpander"] summary span p,
div[data-testid="stExpander"] summary {
    color: #e0eaff !important;
    font-weight: 600 !important;
}

/* General paragraph text inside the app */
.stMarkdown p {
    color: #ccd8ee;
}

/* Checkbox label */
.stCheckbox span {
    color: #e0eaff !important;
}

/* Tab labels */
.stTabs [data-baseweb="tab"] p {
    color: #aabbdd !important;
}
</style>
""",
    unsafe_allow_html=True,
)

# ============================================================
# SESSION STATE INIT
# ============================================================

if "pilecaps" not in st.session_state:
    st.session_state.pilecaps = []

if "editing_pilecap_index" not in st.session_state:
    st.session_state.editing_pilecap_index = None

if "current_project_name" not in st.session_state:
    st.session_state.current_project_name = ""

if "current_project_path" not in st.session_state:
    st.session_state.current_project_path = None

if "project_loaded" not in st.session_state:
    st.session_state.project_loaded = False

if "save_as_confirm" not in st.session_state:
    st.session_state.save_as_confirm = False

if "project_info" not in st.session_state:
    st.session_state.project_info = {
        "project_name": "",
        "client": "",
        "prepared_by": "",
        "date": date.today(),
        "wastage_pct": 5.0,
    }

# ============================================================
# AUTO-SAVE HELPER
# ============================================================

def _auto_save_if_active():
    """Auto-save the active project after any pile cap mutation."""
    if st.session_state.current_project_path:
        try:
            proj_data = build_project_data(st.session_state)
            save_project_to_disk(proj_data, st.session_state.current_project_path)
        except Exception as e:
            st.warning(f"⚠️ Auto-save failed: {e}")
    else:
        st.warning("⚠️ Project is not saved yet. Use **💾 Save** in the sidebar to persist your data.")


# ============================================================
# SIDEBAR — PROJECT MANAGER
# ============================================================

with st.sidebar:
    st.subheader("📁 Projects")

    # List saved project files
    project_files = sorted(PROJECTS_DIR.glob("*.json"))
    project_names_on_disk = [f.stem for f in project_files]

    # Current project display
    st.markdown(
        "<div style='color:#8899bb;font-size:0.78rem;margin-bottom:4px;'>Current Project</div>",
        unsafe_allow_html=True,
    )
    new_proj_name_input = st.text_input(
        "Project Name",
        value=st.session_state.current_project_name,
        key="sidebar_proj_name",
        label_visibility="collapsed",
        placeholder="e.g. Site_A_Pilecap",
    )
    if new_proj_name_input != st.session_state.current_project_name:
        st.session_state.current_project_name = new_proj_name_input

    st.markdown(
        "<div style='color:#8899bb;font-size:0.78rem;margin-top:10px;margin-bottom:4px;'>Saved Projects</div>",
        unsafe_allow_html=True,
    )
    if project_names_on_disk:
        selected_proj_file = st.selectbox(
            "Saved Projects",
            project_names_on_disk,
            key="sidebar_proj_select",
            label_visibility="collapsed",
        )
    else:
        st.markdown("<div style='color:#556677;font-size:0.8rem;font-style:italic;'>No saved projects yet.</div>", unsafe_allow_html=True)
        selected_proj_file = None

    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        open_btn = st.button("📂 Open", key="sb_open", use_container_width=True, disabled=(selected_proj_file is None))
        save_btn = st.button("💾 Save", key="sb_save", use_container_width=True)
    with btn_col2:
        save_as_btn = st.button("📋 Save As", key="sb_save_as", use_container_width=True)
        new_btn = st.button("🆕 New", key="sb_new", use_container_width=True)

    delete_btn = st.button("🗑️ Delete Project", key="sb_delete", use_container_width=True, disabled=(selected_proj_file is None))

    st.markdown("---")

    # ── OPEN PROJECT ──
    if open_btn and selected_proj_file:
        open_path = PROJECTS_DIR / f"{selected_proj_file}.json"
        try:
            proj_data = load_project_from_disk(open_path)
            st.session_state.project_info.update({
                "project_name": proj_data.get("project_name", ""),
                "client": proj_data.get("client", ""),
                "prepared_by": proj_data.get("prepared_by", ""),
                "date": date.today(),
                "wastage_pct": proj_data.get("project_settings", {}).get("wastage_percent", 5.0),
            })
            raw_pcs = proj_data.get("pilecaps", [])
            st.session_state.pilecaps = [recalculate_pilecap_from_inputs(pc) for pc in raw_pcs]
            st.session_state.current_project_name = proj_data.get("project_name", selected_proj_file)
            st.session_state.current_project_path = open_path
            st.session_state.editing_pilecap_index = None
            st.session_state.project_loaded = True
            st.success(f"✅ Opened: {selected_proj_file}")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Could not open project: {e}")

    # ── SAVE PROJECT ──
    if save_btn:
        _proj_name = st.session_state.current_project_name.strip()
        if not _proj_name:
            st.warning("⚠️ Enter a project name first.")
        else:
            _safe = safe_filename(_proj_name)
            _save_path = PROJECTS_DIR / f"{_safe}.json"
            try:
                proj_data = build_project_data(st.session_state)
                save_project_to_disk(proj_data, _save_path)
                st.session_state.current_project_path = _save_path
                st.success(f"✅ Saved: {_safe}.json")
            except Exception as e:
                st.error(f"❌ Could not save project: {e}")

    # ── SAVE AS ──
    if save_as_btn:
        st.session_state.save_as_confirm = True

    if st.session_state.save_as_confirm:
        sa_name = st.text_input("New project name:", key="sb_save_as_name")
        sa_col1, sa_col2 = st.columns(2)
        with sa_col1:
            if st.button("Confirm Save As", key="sb_sa_confirm"):
                if sa_name.strip():
                    _safe_sa = safe_filename(sa_name.strip())
                    _sa_path = PROJECTS_DIR / f"{_safe_sa}.json"
                    if _sa_path.exists():
                        st.warning(f"⚠️ '{_safe_sa}.json' already exists. Saving will overwrite it.")
                    try:
                        st.session_state.current_project_name = sa_name.strip()
                        proj_data = build_project_data(st.session_state)
                        save_project_to_disk(proj_data, _sa_path)
                        st.session_state.current_project_path = _sa_path
                        st.session_state.save_as_confirm = False
                        st.success(f"✅ Saved As: {_safe_sa}.json")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Could not save: {e}")
                else:
                    st.warning("Enter a name.")
        with sa_col2:
            if st.button("Cancel", key="sb_sa_cancel"):
                st.session_state.save_as_confirm = False
                st.rerun()

    # ── NEW PROJECT ──
    if new_btn:
        st.session_state.pilecaps = []
        st.session_state.editing_pilecap_index = None
        st.session_state.current_project_name = ""
        st.session_state.current_project_path = None
        st.session_state.project_loaded = False
        st.session_state.project_info = {
            "project_name": "",
            "client": "",
            "prepared_by": "",
            "date": date.today(),
            "wastage_pct": 5.0,
        }
        st.success("🆕 New project started.")
        st.rerun()

    # ── DELETE PROJECT ──
    if delete_btn and selected_proj_file:
        del_path = PROJECTS_DIR / f"{selected_proj_file}.json"
        try:
            del_path.unlink()
            st.success(f"🗑️ Deleted: {selected_proj_file}.json")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Could not delete: {e}")

    # ── Status indicator ──
    if st.session_state.current_project_path:
        st.markdown(
            f"<div style='color:#00c853;font-size:0.75rem;margin-top:6px;'>● Active: {st.session_state.current_project_path.stem}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div style='color:#ffaa00;font-size:0.75rem;margin-top:6px;'>⚠ No project file active. Use Save to persist.</div>",
            unsafe_allow_html=True,
        )

# ============================================================
# TITLE
# ============================================================

st.markdown("# 🏗️ Pile Cap BBS Calculator")
st.markdown(
    "<p style='color:#8899bb;margin-top:-10px;'>Bar Bending Schedule Calculator for Multiple Pile Cap Types | Version 1</p>",
    unsafe_allow_html=True,
)

st.markdown("---")

# ============================================================
# PROJECT INFORMATION
# ============================================================

with st.expander("📋 Project Information", expanded=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        proj_name = st.text_input("Project Name", value=st.session_state.project_info["project_name"], key="proj_name")
        client = st.text_input("Client / Site", value=st.session_state.project_info["client"], key="proj_client")
    with col2:
        prepared_by = st.text_input(
            "Prepared By", value=st.session_state.project_info["prepared_by"], key="proj_prepared_by"
        )
        proj_date = st.date_input("Date", value=st.session_state.project_info["date"], key="proj_date")
    with col3:
        wastage_pct = st.number_input(
            "Default Wastage %",
            min_value=0.0,
            max_value=20.0,
            value=float(st.session_state.project_info["wastage_pct"]),
            step=0.5,
            key="proj_wastage",
        )
        st.markdown(
            "<div class='info-box'>Unit System: <b>mm</b> for geometry · <b>m</b> for running length · <b>kg</b> for weight</div>",
            unsafe_allow_html=True,
        )

    st.session_state.project_info.update(
        {
            "project_name": proj_name,
            "client": client,
            "prepared_by": prepared_by,
            "date": proj_date,
            "wastage_pct": wastage_pct,
        }
    )

# ============================================================
# SAVED PILE CAP TYPES LIST
# ============================================================

st.markdown("## 📦 Saved Pile Cap Types")

if st.session_state.pilecaps:
    summary_rows = []
    for pc in st.session_state.pilecaps:
        s = calculate_pilecap_summary(pc)
        summary_rows.append(
            {
                "Pile Cap Mark": s["pilecap_mark"],
                "Repetition": s["repetition_qty"],
                "Area m²": f"{s['area_m2']:.3f}",
                "Perimeter m": f"{s['perimeter_m']:.3f}",
                "Steel per Cap kg": f"{s['steel_per_cap_kg']:.2f}",
                "Total Steel kg": f"{s['total_steel_kg']:.2f}",
                "RMC per Cap m³": f"{s['rmc_per_cap_m3']:.3f}",
                "Total RMC m³": f"{s['total_rmc_m3']:.3f}",
            }
        )
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

    col_manage, col_reset = st.columns([2, 2])
    with col_manage:
        marks_available = [pc["pilecap_mark"] for pc in st.session_state.pilecaps]
        manage_mark = st.selectbox("Select Pile Cap to Manage", marks_available, key="manage_mark")
        selected_index = marks_available.index(manage_mark)

        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("✏️ Edit", key="btn_edit", use_container_width=True):
                st.session_state.editing_pilecap_index = selected_index
                st.rerun()
        with c2:
            if st.button("📄 Duplicate", key="btn_duplicate", use_container_width=True):
                dup_pc = st.session_state.pilecaps[selected_index].copy()
                dup_pc["pilecap_mark"] = dup_pc["pilecap_mark"] + "_Copy"
                st.session_state.pilecaps.append(dup_pc)
                _auto_save_if_active()
                st.success(f"Duplicated as {dup_pc['pilecap_mark']}")
                st.rerun()
        with c3:
            if st.button("🗑️ Delete", key="btn_delete_single", use_container_width=True):
                if st.session_state.editing_pilecap_index == selected_index:
                    st.session_state.editing_pilecap_index = None
                elif st.session_state.editing_pilecap_index is not None and st.session_state.editing_pilecap_index > selected_index:
                    st.session_state.editing_pilecap_index -= 1

                st.session_state.pilecaps.pop(selected_index)
                _auto_save_if_active()
                st.success(f"Deleted pile cap type: {manage_mark}")
                st.rerun()
    with col_reset:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("⚠️ Reset Project (Delete All)", key="btn_reset"):
            st.session_state.pilecaps = []
            st.session_state.editing_pilecap_index = None
            st.success("Project reset.")
            st.rerun()
else:
    st.markdown(
        "<div class='info-box'>No pile cap types saved yet. Use the form below to add your first pile cap type.</div>",
        unsafe_allow_html=True,
    )

st.markdown("---")

# ============================================================
# ADD / EDIT PILE CAP TYPE
# ============================================================

is_editing = st.session_state.editing_pilecap_index is not None
edit_pc = {}
if is_editing:
    if st.session_state.editing_pilecap_index < len(st.session_state.pilecaps):
        edit_pc = st.session_state.pilecaps[st.session_state.editing_pilecap_index]
    else:
        st.session_state.editing_pilecap_index = None
        is_editing = False

expander_title = f"✏️ Edit Pile Cap Type: {edit_pc.get('pilecap_mark')}" if is_editing else "➕ Add New Pile Cap Type"

with st.expander(expander_title, expanded=True):

    # -- Basic Information --
    st.markdown("<div class='section-header'>🔖 Basic Information</div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        pc_mark = st.text_input("Pile Cap Mark (e.g. P1)", value=edit_pc.get("pilecap_mark", "P1"), key="pc_mark")
        repetition_qty = st.number_input("Repetition Quantity", min_value=1, value=int(edit_pc.get("repetition_qty", 1)), step=1, key="pc_rep_qty")
    with col2:
        depth_mm = st.number_input("Pile Cap Depth (mm)", min_value=100, value=int(edit_pc.get("depth_mm", 1100)), step=50, key="pc_depth")
        cg_opts = ["M20", "M25", "M30", "M35", "M40"]
        concrete_grade = st.selectbox("Concrete Grade", cg_opts, index=cg_opts.index(edit_pc.get("concrete_grade", "M30")) if edit_pc.get("concrete_grade", "M30") in cg_opts else 2, key="pc_conc")
    with col3:
        sg_opts = ["Fe415", "Fe500", "Fe550"]
        steel_grade = st.selectbox("Steel Grade", sg_opts, index=sg_opts.index(edit_pc.get("steel_grade", "Fe500")) if edit_pc.get("steel_grade", "Fe500") in sg_opts else 1, key="pc_steel")
        remarks = st.text_area("Remarks", value=edit_pc.get("remarks", "As per drawing"), height=70, key="pc_remarks")

    st.markdown("<div class='section-header'>📏 Cover Settings</div>", unsafe_allow_html=True)
    cov_col1, cov_col2, cov_col3 = st.columns(3)
    with cov_col1:
        bottom_cover = st.number_input("Bottom Clear Cover (mm)", min_value=0, value=int(edit_pc.get("covers", {}).get("bottom", 75)), step=5, key="pc_bot_cov")
    with cov_col2:
        top_cover = st.number_input("Top Clear Cover (mm)", min_value=0, value=int(edit_pc.get("covers", {}).get("top", 75)), step=5, key="pc_top_cov")
    with cov_col3:
        side_cover = st.number_input("Side Clear Cover (mm)", min_value=0, value=int(edit_pc.get("covers", {}).get("side", 75)), step=5, key="pc_side_cov")

    # -- Shape Coordinates — Custom Polygon Only --
    st.markdown("<div class='section-header'>📐 Pile Cap Shape Coordinates</div>", unsafe_allow_html=True)
    st.markdown(
        """<div class='info-box'>
        <b>Custom Polygon Input:</b> Enter points in order around the outer boundary (clockwise or anticlockwise).
        Start from any corner. Do not repeat the first point at the end — the app closes the polygon automatically.
        Coordinates in <b>mm</b>.
        </div>""",
        unsafe_allow_html=True,
    )

    default_verts_saved = edit_pc.get("vertices", [(0, 0), (0, 0), (0, 0), (0, 0)])
    n_vertices = st.number_input("Number of Vertices / Corners", min_value=3, max_value=20, value=len(default_verts_saved), step=1, key="pc_nverts")
    default_verts = default_verts_saved + [(0, 0)] * max(0, int(n_vertices) - len(default_verts_saved))

    st.markdown("<p style='color:#e0eaff;font-weight:600;margin-bottom:4px;'>Enter Coordinates (mm):</p>", unsafe_allow_html=True)
    vertices = []
    for i in range(n_vertices):
        dv = default_verts[i] if i < len(default_verts) else (0, 0)
        c1, c2 = st.columns(2)
        with c1:
            x = st.number_input(f"P{i+1} X (mm)", value=float(dv[0]), step=100.0, key=f"vx_{i}", format="%.0f")
        with c2:
            y = st.number_input(f"P{i+1} Y (mm)", value=float(dv[1]), step=100.0, key=f"vy_{i}", format="%.0f")
        vertices.append((x, y))

    # -- Shape Preview (auto-update) --
    st.markdown("<div class='section-header'>🖼️ Shape Preview</div>", unsafe_allow_html=True)

    is_valid, val_msg = validate_polygon(vertices)

    if is_valid and SHAPELY_AVAILABLE:
        outer_poly = Polygon(vertices)
        area_mm2 = outer_poly.area
        perimeter_mm = outer_poly.length
        inner_poly, inner_err = create_inner_polygon(outer_poly, side_cover)

        col_plot, col_metrics = st.columns([2, 1])
        with col_plot:
            fig = plot_polygon_with_bars(vertices, inner_polygon=inner_poly, title=f"Pile Cap Shape — {pc_mark}")
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

        with col_metrics:
            metrics = {
                "Area m²": f"{area_mm2/1_000_000:.4f}",
                "Area mm²": f"{area_mm2:,.0f}",
                "Perimeter m": f"{perimeter_mm/1000:.4f}",
                "Max X dim mm": f"{max(v[0] for v in vertices) - min(v[0] for v in vertices):.0f}",
                "Max Y dim mm": f"{max(v[1] for v in vertices) - min(v[1] for v in vertices):.0f}",
            }
            for k, v in metrics.items():
                st.markdown(
                    f"<div class='metric-card'><div class='metric-value'>{v}</div><div class='metric-label'>{k}</div></div>",
                    unsafe_allow_html=True,
                )

        if inner_err:
            st.warning(f"⚠️ Inner polygon issue: {inner_err}")
    else:
        if not is_valid:
            st.error(f"❌ Invalid polygon: {val_msg}")
        if not SHAPELY_AVAILABLE:
            st.error("❌ Shapely is not installed. Run: `pip install shapely`")
        inner_poly = None
        area_mm2 = calculate_polygon_area(vertices)
        perimeter_mm = calculate_polygon_perimeter(vertices)
        outer_poly = None

    # -- Reinforcement Schedule --
    st.markdown("<div class='section-header'>🔩 Reinforcement Schedule</div>", unsafe_allow_html=True)

    rebar_groups = {
        "bottom_x": {"label": "Bottom X Bars", "layer": "Bottom", "direction": "X", "default_dia": 20, "default_spacing": 100},
        "bottom_y": {"label": "Bottom Y Bars", "layer": "Bottom", "direction": "Y", "default_dia": 20, "default_spacing": 100},
        "top_x": {"label": "Top X Bars", "layer": "Top", "direction": "X", "default_dia": 12, "default_spacing": 150},
        "top_y": {"label": "Top Y Bars", "layer": "Top", "direction": "Y", "default_dia": 12, "default_spacing": 150},
    }

    rebar_inputs = {}
    rebar_inputs_saved = edit_pc.get("reinforcement_inputs", {})
    rebar_tabs = st.tabs([v["label"] for v in rebar_groups.values()])

    for tab, (grp_key, grp_meta) in zip(rebar_tabs, rebar_groups.items()):
        with tab:
            saved_grp = rebar_inputs_saved.get(grp_key, {})
            enable = st.checkbox(f"Enable {grp_meta['label']}", value=saved_grp.get("enable", True), key=f"rb_en_{grp_key}")
            if enable:
                rc1, rc2 = st.columns(2)
                with rc1:
                    saved_dia = saved_grp.get("diameter_mm", grp_meta["default_dia"])
                    dia = st.selectbox(
                        "Diameter (mm)",
                        DIAMETER_OPTIONS,
                        index=DIAMETER_OPTIONS.index(saved_dia) if saved_dia in DIAMETER_OPTIONS else DIAMETER_OPTIONS.index(grp_meta["default_dia"]),
                        key=f"rb_dia_{grp_key}",
                    )
                    spacing = st.number_input(
                        "Spacing C/C (mm)",
                        min_value=50,
                        max_value=500,
                        value=int(saved_grp.get("spacing_mm", grp_meta["default_spacing"])),
                        step=25,
                        key=f"rb_sp_{grp_key}",
                    )
                with rc2:
                    bend = st.number_input(
                        "U-shape Extension per Side (mm)",
                        min_value=0,
                        max_value=5000,
                        value=int(saved_grp.get("u_shape_bend_per_side_mm", 0)),
                        step=50,
                        key=f"rb_bend_{grp_key}",
                        help="Additional length added to both ends (e.g. anchorage hook). 0 = straight bar clipped to polygon only.",
                    )

                rebar_inputs[grp_key] = {
                    "enable": True,
                    "diameter_mm": dia,
                    "spacing_mm": spacing,
                    "u_shape_bend_per_side_mm": bend,
                    "label": grp_meta["label"],
                    "layer": grp_meta["layer"],
                    "direction": grp_meta["direction"],
                }
            else:
                rebar_inputs[grp_key] = {"enable": False}

    # -- Binder Settings --
    st.markdown("<div class='section-header'>🔗 Binder Settings</div>", unsafe_allow_html=True)
    binder_saved = edit_pc.get("binder_inputs", {})
    bnd_en = st.checkbox("Enable Binders", value=binder_saved.get("enable", True), key="bnd_en")
    binder_inputs = {"enable": bnd_en}
    if bnd_en:
        b1, b2 = st.columns(2)
        with b1:
            saved_bnd_dia = binder_saved.get("diameter_mm", 12)
            bnd_dia = st.selectbox("Binder Diameter (mm)", DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(saved_bnd_dia) if saved_bnd_dia in DIAMETER_OPTIONS else DIAMETER_OPTIONS.index(12), key="bnd_dia")
            bnd_sp = st.number_input("Binder Spacing Along Depth (mm)", min_value=50, max_value=500, value=int(binder_saved.get("spacing_mm", 150)), step=25, key="bnd_sp")
        with b2:
            bnd_lap_mult = st.number_input("Binder Lap Multiplier (×D)", min_value=10, max_value=100, value=int(binder_saved.get("lap_multiplier", 50)), step=5, key="bnd_lap",
                help="Default 50D. Binder lap = Lap Multiplier × Binder Diameter.")
            bnd_extra = st.number_input("Additional Allowance (mm)", min_value=0, value=int(binder_saved.get("additional_allowance_mm", 0)), step=50, key="bnd_extra")
        binder_inputs.update(
            {
                "diameter_mm": bnd_dia,
                "spacing_mm": bnd_sp,
                "lap_multiplier": bnd_lap_mult,
                "additional_allowance_mm": bnd_extra,
            }
        )

    # -- Chair Settings --
    st.markdown("<div class='section-header'>🪑 Chair Settings</div>", unsafe_allow_html=True)
    chair_saved = edit_pc.get("chair_inputs", {})
    chr_en = st.checkbox("Enable Chairs", value=chair_saved.get("enable", True), key="chr_en")
    chair_inputs = {"enable": chr_en}
    if chr_en:
        _bot_dia = rebar_inputs.get("bottom_x", {}).get("diameter_mm", 0) or \
                   rebar_inputs.get("bottom_y", {}).get("diameter_mm", 0) or 20
        _top_dia = rebar_inputs.get("top_x", {}).get("diameter_mm", 0) or \
                   rebar_inputs.get("top_y", {}).get("diameter_mm", 0) or 12
        auto_chair_height = int(depth_mm) - int(bottom_cover) - int(top_cover) - int(_bot_dia) - int(_top_dia)
        auto_chair_height = max(auto_chair_height, 0)

        st.markdown(
            f"<div class='info-box'>🔢 <b>Auto Chair Height</b> = Depth ({depth_mm}) "
            f"− Bottom Cover ({bottom_cover}) − Top Cover ({top_cover}) "
            f"− Bottom Dia ({_bot_dia}) − Top Dia ({_top_dia}) "
            f"= <b>{auto_chair_height} mm</b></div>",
            unsafe_allow_html=True,
        )

        use_override = st.checkbox("Override chair height manually", value=chair_saved.get("override_height", False), key="chr_override")
        if use_override:
            chr_height = st.number_input("Manual Chair Height (mm)", min_value=1, value=int(chair_saved.get("height_mm", max(auto_chair_height, 100))), step=25, key="chr_h_manual")
        else:
            chr_height = auto_chair_height

        ch1, ch2 = st.columns(2)
        with ch1:
            saved_chr_dia = chair_saved.get("diameter_mm", 12)
            chr_dia = st.selectbox("Chair Diameter (mm)", DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(saved_chr_dia) if saved_chr_dia in DIAMETER_OPTIONS else DIAMETER_OPTIONS.index(12), key="chr_dia")
            chr_density = st.number_input("Chair Density (per m²)", min_value=0.1, value=float(chair_saved.get("density_per_m2", 1.0)), step=0.5, key="chr_dens")
        with ch2:
            chr_top = st.number_input("Chair Top Horizontal Length (mm)", min_value=0, value=int(chair_saved.get("top_length_mm", 300)), step=50, key="chr_top")
            chr_leg = st.number_input("Chair Leg Length (mm)", min_value=0, value=int(chair_saved.get("leg_length_mm", 300)), step=50, key="chr_leg")

        st.markdown(
            f"<div class='info-box'>📏 <b>Chair Length Each</b> = Height ({chr_height}) + Top ({chr_top}) + 2×Leg ({chr_leg}) "
            f"= <b>{chr_height + chr_top + 2*chr_leg} mm</b></div>",
            unsafe_allow_html=True,
        )

        chair_inputs.update(
            {
                "diameter_mm": chr_dia,
                "density_per_m2": chr_density,
                "height_mm": chr_height,
                "top_length_mm": chr_top,
                "leg_length_mm": chr_leg,
                "override_height": use_override,
            }
        )

    # -- RMC Settings --
    st.markdown("<div class='section-header'>🧱 RMC (Concrete) Settings</div>", unsafe_allow_html=True)
    rmc_saved = edit_pc.get("rmc_inputs", {})
    rmc_en = st.checkbox("Enable RMC Calculation", value=rmc_saved.get("enable", True), key="rmc_en")
    rmc_inputs = {"enable": rmc_en}

    # -- CALCULATE & SAVE BUTTON --
    st.markdown("---")
    col_calc, col_clear = st.columns(2)
    with col_calc:
        btn_label = "✅ Update Pile Cap Type" if is_editing else "✅ Calculate & Save Pile Cap Type"
        calc_btn = st.button(btn_label, key="btn_calc", type="primary")
    with col_clear:
        clear_btn_label = "❌ Cancel Edit" if is_editing else "🔄 Clear Current Input (Reset Form)"
        clear_btn = st.button(clear_btn_label, key="btn_clear")

    if clear_btn:
        if is_editing:
            st.session_state.editing_pilecap_index = None
        st.rerun()

    if calc_btn:
        errors = []
        if not pc_mark.strip():
            errors.append("Pile cap mark cannot be empty.")
        if repetition_qty < 1:
            errors.append("Repetition quantity must be at least 1.")
        if any(pc["pilecap_mark"] == pc_mark.strip() for i, pc in enumerate(st.session_state.pilecaps) if not (is_editing and i == st.session_state.editing_pilecap_index)):
            errors.append(f"Pile cap mark '{pc_mark}' already exists. Please choose a unique mark.")

        ok, val_msg2 = validate_polygon(vertices)
        if not ok:
            errors.append(f"Polygon invalid: {val_msg2}")

        if not SHAPELY_AVAILABLE:
            errors.append("Shapely is required. Install with: pip install shapely")

        at_least_one_rebar = any(v.get("enable", False) for v in rebar_inputs.values())
        if not at_least_one_rebar:
            errors.append("At least one reinforcement group must be enabled.")

        if errors:
            for e in errors:
                st.error(f"❌ {e}")
        else:
            try:
                outer_poly2 = Polygon(vertices)
                inner_poly2, inner_err2 = create_inner_polygon(outer_poly2, side_cover)
                if inner_err2:
                    st.error(f"❌ {inner_err2}")
                else:
                    # Generate bars
                    h_bars_bottom, v_bars_bottom = [], []
                    h_bars_top, v_bars_top = [], []

                    if rebar_inputs.get("bottom_x", {}).get("enable"):
                        h_bars_bottom = generate_horizontal_bars(
                            inner_poly2, rebar_inputs["bottom_x"]["spacing_mm"], rebar_inputs["bottom_x"]
                        )
                    if rebar_inputs.get("bottom_y", {}).get("enable"):
                        v_bars_bottom = generate_vertical_bars(
                            inner_poly2, rebar_inputs["bottom_y"]["spacing_mm"], rebar_inputs["bottom_y"]
                        )
                    if rebar_inputs.get("top_x", {}).get("enable"):
                        h_bars_top = generate_horizontal_bars(
                            inner_poly2, rebar_inputs["top_x"]["spacing_mm"], rebar_inputs["top_x"]
                        )
                    if rebar_inputs.get("top_y", {}).get("enable"):
                        v_bars_top = generate_vertical_bars(
                            inner_poly2, rebar_inputs["top_y"]["spacing_mm"], rebar_inputs["top_y"]
                        )

                    # Build BBS rows
                    all_individual_rows = []
                    if h_bars_bottom:
                        all_individual_rows += build_bbs_rows_from_bars(h_bars_bottom, "Bottom X", "Bottom", "X", repetition_qty)
                    if v_bars_bottom:
                        all_individual_rows += build_bbs_rows_from_bars(v_bars_bottom, "Bottom Y", "Bottom", "Y", repetition_qty)
                    if h_bars_top:
                        all_individual_rows += build_bbs_rows_from_bars(h_bars_top, "Top X", "Top", "X", repetition_qty)
                    if v_bars_top:
                        all_individual_rows += build_bbs_rows_from_bars(v_bars_top, "Top Y", "Top", "Y", repetition_qty)

                    grouped_rows = group_bbs_rows(all_individual_rows, pc_mark.strip(), repetition_qty)

                    # Binder
                    inner_perimeter_mm = inner_poly2.length
                    binder_row = calculate_binder(inner_perimeter_mm, depth_mm, binder_inputs, repetition_qty)
                    if binder_row:
                        binder_row["pilecap_mark"] = pc_mark.strip()
                        grouped_rows.append(binder_row)

                    # Chair
                    chair_row = calculate_chairs(outer_poly2.area, chair_inputs, repetition_qty)
                    if chair_row:
                        chair_row["pilecap_mark"] = pc_mark.strip()
                        grouped_rows.append(chair_row)

                    # Build and store the complete pile cap record
                    pc_record = {
                        "pilecap_mark": pc_mark.strip(),
                        "repetition_qty": repetition_qty,
                        "depth_mm": depth_mm,
                        "covers": {
                            "bottom": bottom_cover,
                            "top": top_cover,
                            "side": side_cover,
                        },
                        "vertices": vertices,
                        "area_mm2": outer_poly2.area,
                        "perimeter_mm": outer_poly2.length,
                        "inner_perimeter_mm": inner_perimeter_mm,
                        "reinforcement_inputs": rebar_inputs,
                        "binder_inputs": binder_inputs,
                        "chair_inputs": chair_inputs,
                        "rmc_inputs": rmc_inputs,
                        "h_bars_bottom": h_bars_bottom,
                        "v_bars_bottom": v_bars_bottom,
                        "h_bars_top": h_bars_top,
                        "v_bars_top": v_bars_top,
                        "bbs_rows": grouped_rows,
                        "binder_row": binder_row,
                        "chair_row": chair_row,
                        "concrete_grade": concrete_grade,
                        "steel_grade": steel_grade,
                        "remarks": remarks,
                    }

                    if is_editing:
                        st.session_state.pilecaps[st.session_state.editing_pilecap_index] = pc_record
                        st.session_state.editing_pilecap_index = None
                        _auto_save_if_active()
                        st.success(f"✅ Pile cap type **{pc_mark.strip()}** updated successfully!")
                    else:
                        st.session_state.pilecaps.append(pc_record)
                        _auto_save_if_active()
                        st.success(f"✅ Pile cap type **{pc_mark.strip()}** calculated and saved successfully!")

                    st.rerun()

            except Exception as e:
                st.error(f"❌ Calculation error: {e}")

# ============================================================
# INDIVIDUAL PILE CAP ANALYSIS
# ============================================================

if st.session_state.pilecaps:
    st.markdown("## 🔍 Individual Pile Cap Analysis")

    for pc in st.session_state.pilecaps:
        mark = pc["pilecap_mark"]
        with st.expander(f"📊 Analysis — {mark} (×{pc['repetition_qty']})", expanded=False):
            s = calculate_pilecap_summary(pc)

            # Summary metrics
            m_cols = st.columns(5)
            metric_data = [
                ("Area m²", f"{s['area_m2']:.3f}"),
                ("Perimeter m", f"{s['perimeter_m']:.3f}"),
                ("Steel/Cap kg", f"{s['steel_per_cap_kg']:.2f}"),
                ("Total Steel kg", f"{s['total_steel_kg']:.2f}"),
                ("Total RMC m³", f"{s['total_rmc_m3']:.3f}"),
            ]
            for col, (label, value) in zip(m_cols, metric_data):
                with col:
                    st.markdown(
                        f"<div class='metric-card'><div class='metric-value'>{value}</div><div class='metric-label'>{label}</div></div>",
                        unsafe_allow_html=True,
                    )

            # Shape preview with bars
            if SHAPELY_AVAILABLE:
                try:
                    outer_poly_i = Polygon(pc["vertices"])
                    inner_poly_i, _ = create_inner_polygon(outer_poly_i, pc["covers"]["side"])
                    fig_i = plot_polygon_with_bars(
                        pc["vertices"],
                        inner_polygon=inner_poly_i,
                        h_bars_bottom=pc.get("h_bars_bottom"),
                        v_bars_bottom=pc.get("v_bars_bottom"),
                        h_bars_top=pc.get("h_bars_top"),
                        v_bars_top=pc.get("v_bars_top"),
                        title=f"{mark} — Reinforcement Layout",
                    )
                    st.pyplot(fig_i, use_container_width=True)
                    plt.close(fig_i)
                except Exception:
                    pass

            # Tabs for detailed tables
            tab_bbs, tab_ind, tab_binder, tab_chair, tab_dia = st.tabs(
                ["📋 Grouped BBS", "📏 Individual Bar Lengths", "🔗 Binder", "🪑 Chair", "📊 Diameter Summary"]
            )

            bbs_rows_df = pd.DataFrame(pc.get("bbs_rows", []))

            with tab_bbs:
                if not bbs_rows_df.empty:
                    display_cols = [
                        c for c in [
                            "component", "layer", "direction", "diameter_mm", "spacing_mm",
                            "qty_per_cap", "total_qty", "base_length_mm", "cutting_length_mm",
                            "total_length_m", "unit_weight_kg_m", "total_weight_kg", "shape_code",
                        ]
                        if c in bbs_rows_df.columns
                    ]
                    st.dataframe(bbs_rows_df[display_cols], use_container_width=True, hide_index=True)
                else:
                    st.info("No BBS rows.")

            with tab_ind:
                ind_bar_tabs = st.tabs(["Bottom X", "Bottom Y", "Top X", "Top Y"])
                bar_groups_map = [
                    ("h_bars_bottom", "Bottom X"),
                    ("v_bars_bottom", "Bottom Y"),
                    ("h_bars_top", "Top X"),
                    ("v_bars_top", "Top Y"),
                ]
                for t, (grp_key, lbl) in zip(ind_bar_tabs, bar_groups_map):
                    with t:
                        bars = pc.get(grp_key, [])
                        if bars:
                            df_bars = pd.DataFrame(bars)
                            st.dataframe(df_bars, use_container_width=True, hide_index=True)
                            st.markdown(
                                f"**{len(bars)} bars | Min: {min(b['cutting_length_mm'] for b in bars):.0f}mm | Max: {max(b['cutting_length_mm'] for b in bars):.0f}mm | Avg: {sum(b['cutting_length_mm'] for b in bars)/len(bars):.0f}mm**"
                            )
                        else:
                            st.info(f"No {lbl} bars.")

            with tab_binder:
                bdr = pc.get("binder_row")
                if bdr:
                    st.dataframe(pd.DataFrame([bdr]), use_container_width=True, hide_index=True)
                else:
                    st.info("Binders not enabled for this pile cap.")

            with tab_chair:
                chr_r = pc.get("chair_row")
                if chr_r:
                    st.dataframe(pd.DataFrame([chr_r]), use_container_width=True, hide_index=True)
                else:
                    st.info("Chairs not enabled for this pile cap.")

            with tab_dia:
                if not bbs_rows_df.empty and "diameter_mm" in bbs_rows_df.columns:
                    dia_sum = (
                        bbs_rows_df.groupby("diameter_mm")[["total_length_m", "total_weight_kg"]]
                        .sum()
                        .reset_index()
                    )
                    st.dataframe(dia_sum, use_container_width=True, hide_index=True)

                    # Chart
                    fig_chart, ax_chart = plt.subplots(figsize=(6, 3), facecolor="#1a1a2e")
                    ax_chart.set_facecolor("#0f0f23")
                    colors = ["#00d4ff", "#7b2ff7", "#ff6b6b", "#81c784", "#ffaa00"]
                    bars_chart = ax_chart.bar(
                        [f"T{d}mm" for d in dia_sum["diameter_mm"]],
                        dia_sum["total_weight_kg"],
                        color=colors[: len(dia_sum)],
                    )
                    ax_chart.set_title("Steel by Diameter", color="#ffffff", fontsize=10)
                    ax_chart.tick_params(colors="#aaaacc", labelsize=8)
                    ax_chart.set_ylabel("Weight (kg)", color="#aaaacc", fontsize=8)
                    ax_chart.set_facecolor("#0f0f23")
                    for spine in ax_chart.spines.values():
                        spine.set_edgecolor("#333366")
                    for bar_p, val in zip(bars_chart, dia_sum["total_weight_kg"]):
                        ax_chart.text(
                            bar_p.get_x() + bar_p.get_width() / 2,
                            bar_p.get_height() + 0.5,
                            f"{val:.1f}",
                            ha="center", va="bottom", fontsize=7, color="#ffffff",
                        )
                    plt.tight_layout()
                    st.pyplot(fig_chart, use_container_width=True)
                    plt.close(fig_chart)

            # Component steel chart
            if not bbs_rows_df.empty and "component" in bbs_rows_df.columns:
                comp_sum = bbs_rows_df.groupby("component")[["total_weight_kg"]].sum().reset_index()
                fig_comp, ax_comp = plt.subplots(figsize=(6, 3), facecolor="#1a1a2e")
                ax_comp.set_facecolor("#0f0f23")
                colors2 = ["#00d4ff", "#7b2ff7", "#ff6b6b", "#81c784", "#ffaa00", "#ff8a65"]
                wedges, texts, autotexts = ax_comp.pie(
                    comp_sum["total_weight_kg"],
                    labels=comp_sum["component"],
                    autopct="%1.1f%%",
                    colors=colors2[: len(comp_sum)],
                    textprops={"color": "#ccccee", "fontsize": 8},
                )
                for at in autotexts:
                    at.set_color("white")
                ax_comp.set_title("Steel by Component", color="#ffffff", fontsize=10)
                plt.tight_layout()
                st.pyplot(fig_comp, use_container_width=True)
                plt.close(fig_comp)

# ============================================================
# CUMULATIVE PROJECT ANALYSIS
# ============================================================

if st.session_state.pilecaps:
    st.markdown("---")
    st.markdown("## 📈 Cumulative Project Analysis")

    with st.expander("📊 Project Summary", expanded=True):
        proj_sum = calculate_project_summary(
            st.session_state.pilecaps, st.session_state.project_info["wastage_pct"]
        )

        m_cols2 = st.columns(4)
        with m_cols2[0]:
            st.markdown(f"<div class='metric-card'><div class='metric-value'>{proj_sum['unique_types']}</div><div class='metric-label'>Unique Pile Cap Types</div></div>", unsafe_allow_html=True)
        with m_cols2[1]:
            st.markdown(f"<div class='metric-card'><div class='metric-value'>{proj_sum['total_pile_caps']}</div><div class='metric-label'>Total Pile Caps</div></div>", unsafe_allow_html=True)
        with m_cols2[2]:
            st.markdown(f"<div class='metric-card'><div class='metric-value'>{proj_sum['total_steel_before_wastage_kg']:.1f}</div><div class='metric-label'>Total Steel (kg) Before Wastage</div></div>", unsafe_allow_html=True)
        with m_cols2[3]:
            st.markdown(f"<div class='metric-card'><div class='metric-value'>{proj_sum['total_steel_after_wastage_kg']:.1f}</div><div class='metric-label'>Total Steel (kg) After {proj_sum['wastage_pct']}% Wastage</div></div>", unsafe_allow_html=True)

        m_cols3 = st.columns(3)
        with m_cols3[0]:
            st.markdown(f"<div class='metric-card'><div class='metric-value'>{proj_sum['wastage_kg']:.2f} kg</div><div class='metric-label'>Wastage Steel</div></div>", unsafe_allow_html=True)
        with m_cols3[1]:
            st.markdown(f"<div class='metric-card'><div class='metric-value'>{proj_sum['total_rmc_m3']:.3f}</div><div class='metric-label'>Total RMC m³</div></div>", unsafe_allow_html=True)
        with m_cols3[2]:
            st.markdown(f"<div class='metric-card'><div class='metric-value'>{proj_sum['wastage_pct']}%</div><div class='metric-label'>Wastage %</div></div>", unsafe_allow_html=True)

        # Pile cap-wise summary table
        st.markdown("### Pile Cap-Wise Summary")
        pc_wise_rows = []
        for pc in st.session_state.pilecaps:
            s = calculate_pilecap_summary(pc)
            pc_wise_rows.append(
                {
                    "Pile Cap": s["pilecap_mark"],
                    "Repetition": s["repetition_qty"],
                    "Area m²": f"{s['area_m2']:.3f}",
                    "Perimeter m": f"{s['perimeter_m']:.3f}",
                    "Steel/Cap kg": f"{s['steel_per_cap_kg']:.2f}",
                    "Total Steel kg": f"{s['total_steel_kg']:.2f}",
                    "RMC/Cap m³": f"{s['rmc_per_cap_m3']:.3f}",
                    "Total RMC m³": f"{s['total_rmc_m3']:.3f}",
                }
            )
        st.dataframe(pd.DataFrame(pc_wise_rows), use_container_width=True, hide_index=True)

        # Component-wise summary
        st.markdown("### Component-Wise Summary")
        all_bbs_rows = []
        for pc in st.session_state.pilecaps:
            all_bbs_rows.extend(pc.get("bbs_rows", []))

        if all_bbs_rows:
            all_df = pd.DataFrame(all_bbs_rows)
            if "component" in all_df.columns:
                comp_grp = all_df.groupby("component")[["total_length_m", "total_weight_kg"]].sum().reset_index()
                comp_grp.columns = ["Component", "Total Length m", "Total Weight kg"]
                comp_grp["Total Length m"] = comp_grp["Total Length m"].round(3)
                comp_grp["Total Weight kg"] = comp_grp["Total Weight kg"].round(3)
                st.dataframe(comp_grp, use_container_width=True, hide_index=True)

            # Diameter-wise summary
            st.markdown("### Diameter-Wise Summary")
            if "diameter_mm" in all_df.columns:
                dia_grp = all_df.groupby("diameter_mm")[["total_length_m", "total_weight_kg"]].sum().reset_index()
                dia_grp.columns = ["Diameter mm", "Total Length m", "Total Weight kg"]
                dia_grp["Total Length m"] = dia_grp["Total Length m"].round(3)
                dia_grp["Total Weight kg"] = dia_grp["Total Weight kg"].round(3)
                st.dataframe(dia_grp, use_container_width=True, hide_index=True)

            # Charts
            ch_col1, ch_col2 = st.columns(2)
            with ch_col1:
                if "component" in all_df.columns:
                    comp_grp2 = all_df.groupby("component")["total_weight_kg"].sum().reset_index()
                    fig_c, ax_c = plt.subplots(figsize=(5, 4), facecolor="#1a1a2e")
                    ax_c.set_facecolor("#0f0f23")
                    colors3 = ["#00d4ff", "#7b2ff7", "#ff6b6b", "#81c784", "#ffaa00", "#ff8a65"]
                    ax_c.bar(comp_grp2["component"], comp_grp2["total_weight_kg"], color=colors3[: len(comp_grp2)])
                    ax_c.set_title("Total Steel by Component (kg)", color="#ffffff", fontsize=10)
                    ax_c.tick_params(colors="#aaaacc", labelsize=8, axis="x", rotation=25)
                    ax_c.tick_params(colors="#aaaacc", labelsize=8)
                    ax_c.set_facecolor("#0f0f23")
                    for spine in ax_c.spines.values():
                        spine.set_edgecolor("#333366")
                    ax_c.set_ylabel("kg", color="#aaaacc", fontsize=8)
                    plt.tight_layout()
                    st.pyplot(fig_c, use_container_width=True)
                    plt.close(fig_c)

            with ch_col2:
                if "diameter_mm" in all_df.columns:
                    dia_grp2 = all_df.groupby("diameter_mm")["total_weight_kg"].sum().reset_index()
                    fig_d, ax_d = plt.subplots(figsize=(5, 4), facecolor="#1a1a2e")
                    ax_d.set_facecolor("#0f0f23")
                    wedges_d, texts_d, at_d = ax_d.pie(
                        dia_grp2["total_weight_kg"],
                        labels=[f"T{d}mm" for d in dia_grp2["diameter_mm"]],
                        autopct="%1.1f%%",
                        colors=colors3[: len(dia_grp2)],
                        textprops={"color": "#ccccee", "fontsize": 8},
                    )
                    for a in at_d:
                        a.set_color("white")
                    ax_d.set_title("Steel Distribution by Diameter", color="#ffffff", fontsize=10)
                    plt.tight_layout()
                    st.pyplot(fig_d, use_container_width=True)
                    plt.close(fig_d)

# ============================================================
# EXPORT SECTION
# ============================================================

if st.session_state.pilecaps:
    st.markdown("---")
    st.markdown("## 📥 Export to Excel")

    if OPENPYXL_AVAILABLE:
        _pname = (
            st.session_state.project_info.get("project_name", "Project").strip() or
            st.session_state.current_project_name.strip() or
            "Project"
        )
        filename = f"{safe_filename(_pname)}_BBS.xlsx"

        if st.button("📊 Generate & Download Excel BBS Report", key="btn_export"):
            if not st.session_state.pilecaps:
                st.warning("⚠️ No BBS data available to export.")
            else:
                try:
                    excel_bytes = create_excel_export(
                        st.session_state.pilecaps,
                        st.session_state.project_info,
                        st.session_state.project_info["wastage_pct"],
                    )
                    st.download_button(
                        label=f"⬇️ Download {filename}",
                        data=excel_bytes,
                        file_name=filename,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="btn_download",
                    )
                    st.success("✅ Excel file ready! Click the download button above.")
                except Exception as e:
                    st.error(f"❌ Export error: {e}")
    else:
        st.warning("⚠️ openpyxl is not installed. Run: `pip install openpyxl`")

# ============================================================
# FOOTER
# ============================================================

st.markdown("---")
st.markdown(
    """
<div style='text-align:center; color:#445566; font-size:0.8rem; padding:10px 0;'>
    🏗️ Pile Cap BBS Calculator · Version 1 · Built with Streamlit + Shapely
    <br>All bar lengths calculated by polygon intersection — not assumed equal.
</div>
""",
    unsafe_allow_html=True,
)
