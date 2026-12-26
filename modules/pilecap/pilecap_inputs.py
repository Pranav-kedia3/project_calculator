import streamlit as st
import matplotlib.pyplot as plt
from common.tmt import DIAMETER_OPTIONS, CONCRETE_GRADE_OPTIONS
from geometry.polygon import validate_polygon, calculate_polygon_area, calculate_polygon_perimeter, create_inner_polygon, SHAPELY_AVAILABLE
from geometry.plotting import plot_polygon_with_bars
if SHAPELY_AVAILABLE:
    from shapely.geometry import Polygon

def _safe_int(val, default: int, min_val: int, max_val: int | None = None) -> int:
    """Coerce saved numeric input to int, falling back to default when unset and clamping to bounds."""
    try:
        num = int(val) if val is not None else default
    except (TypeError, ValueError):
        num = default
    if min_val > 0 and num <= 0:
        num = default
    if num < min_val:
        num = min_val
    if max_val is not None and num > max_val:
        num = max_val
    return num

def build_pilecap_edit_mapping(record: dict) -> dict:
    mapping = {}
    mapping["pc_mark"] = record.get("pilecap_mark", "P1")
    mapping["pc_rep_qty"] = _safe_int(record.get("repetition_qty", 1), 1, 1)
    mapping["pc_depth"] = _safe_int(record.get("depth_mm", 1100), 1100, 100)
    mapping["pc_conc"] = record.get("concrete_grade", "M30")
    mapping["pc_steel"] = record.get("steel_grade", "Fe500")
    mapping["pc_remarks"] = record.get("remarks", "As per drawing")
    
    cv = record.get("covers", {})
    mapping["pc_bot_cov"] = _safe_int(cv.get("bottom", 75), 75, 0)
    mapping["pc_top_cov"] = _safe_int(cv.get("top", 75), 75, 0)
    mapping["pc_side_cov"] = _safe_int(cv.get("side", 75), 75, 0)
    
    verts = record.get("vertices", [(0,0),(0,0),(0,0),(0,0)])
    mapping["pc_nverts"] = _safe_int(len(verts), 4, 3, 20)
    for i, v in enumerate(verts):
        mapping[f"vx_{i}"] = float(v[0])
        mapping[f"vy_{i}"] = float(v[1])
        
    rb = record.get("reinforcement_inputs", {})
    for grp_key, gmeta in [("bottom_x", 20), ("bottom_y", 20), ("top_x", 12), ("top_y", 12)]:
        g = rb.get(grp_key, {})
        default_sp = 100 if "bottom" in grp_key else 150
        mapping[f"rb_en_{grp_key}"] = g.get("enable", True)
        mapping[f"rb_dia_{grp_key}"] = g.get("diameter_mm", gmeta)
        mapping[f"rb_sp_{grp_key}"] = _safe_int(g.get("spacing_mm", default_sp), default_sp, 50, 500)
        mapping[f"rb_bend_{grp_key}"] = _safe_int(g.get("u_shape_bend_per_side_mm", 0), 0, 0, 5000)
        
    bnd = record.get("binder_inputs", {})
    mapping["bnd_en"] = bnd.get("enable", True)
    mapping["bnd_dia"] = bnd.get("diameter_mm", 12)
    mapping["bnd_sp"] = _safe_int(bnd.get("spacing_mm", 150), 150, 50, 500)
    mapping["bnd_lap"] = _safe_int(bnd.get("lap_multiplier", 50), 50, 10, 100)
    mapping["bnd_extra"] = _safe_int(bnd.get("additional_allowance_mm", 0), 0, 0)
    
    chr_dict = record.get("chair_inputs", {})
    mapping["chr_en"] = chr_dict.get("enable", True)
    mapping["chr_override"] = chr_dict.get("override_height", False)
    mapping["chr_h_manual"] = _safe_int(chr_dict.get("height_mm", 100), 100, 1)
    mapping["chr_dia"] = chr_dict.get("diameter_mm", 12)
    mapping["chr_dens"] = max(0.1, float(chr_dict.get("density_per_m2", 1.0)))
    mapping["chr_top"] = _safe_int(chr_dict.get("top_length_mm", 300), 300, 0)
    mapping["chr_leg"] = _safe_int(chr_dict.get("leg_length_mm", 300), 300, 0)
    
    mapping["rmc_en"] = record.get("rmc_inputs", {}).get("enable", True)
    return mapping

def render_pilecap_inputs(edit_pc: dict) -> dict:
    inputs = {}
    
    st.markdown("<div class='section-header'>🔖 Basic Information</div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        inputs["pilecap_mark"] = st.text_input("Pile Cap Mark", value=edit_pc.get("pilecap_mark", "P1"), key="pc_mark")
        inputs["repetition_qty"] = st.number_input("Repetition Quantity", min_value=1, value=_safe_int(edit_pc.get("repetition_qty", 1), 1, 1), step=1, key="pc_rep_qty")
    with col2:
        inputs["depth_mm"] = st.number_input("Pile Cap Depth (mm)", min_value=100, value=_safe_int(edit_pc.get("depth_mm", 1100), 1100, 100), step=50, key="pc_depth")
        cg_opts = CONCRETE_GRADE_OPTIONS
        saved_cg = edit_pc.get("concrete_grade", "M30")
        inputs["concrete_grade"] = st.selectbox("Concrete Grade", cg_opts, index=cg_opts.index(saved_cg) if saved_cg in cg_opts else cg_opts.index("M30"), key="pc_conc")
    with col3:
        sg_opts = ["Fe415", "Fe500", "Fe550"]
        inputs["steel_grade"] = st.selectbox("Steel Grade", sg_opts, index=sg_opts.index(edit_pc.get("steel_grade", "Fe500")) if edit_pc.get("steel_grade", "Fe500") in sg_opts else 1, key="pc_steel")
        inputs["remarks"] = st.text_area("Remarks", value=edit_pc.get("remarks", "As per drawing"), height=70, key="pc_remarks")

    st.markdown("<div class='section-header'>📏 Cover Settings</div>", unsafe_allow_html=True)
    cov_col1, cov_col2, cov_col3 = st.columns(3)
    with cov_col1:
        bottom_cover = st.number_input("Bottom Clear Cover (mm)", min_value=0, value=_safe_int(edit_pc.get("covers", {}).get("bottom", 75), 75, 0), step=5, key="pc_bot_cov")
    with cov_col2:
        top_cover = st.number_input("Top Clear Cover (mm)", min_value=0, value=_safe_int(edit_pc.get("covers", {}).get("top", 75), 75, 0), step=5, key="pc_top_cov")
    with cov_col3:
        side_cover = st.number_input("Side Clear Cover (mm)", min_value=0, value=_safe_int(edit_pc.get("covers", {}).get("side", 75), 75, 0), step=5, key="pc_side_cov")
    
    inputs["covers"] = {"bottom": bottom_cover, "top": top_cover, "side": side_cover}

    st.markdown("<div class='section-header'>📐 Pile Cap Shape Coordinates</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='info-box'><b>Custom Polygon Input:</b> Enter points in order around the outer boundary. Coordinates in <b>mm</b>.</div>",
        unsafe_allow_html=True,
    )

    default_verts_saved = edit_pc.get("vertices", [(0, 0), (0, 0), (0, 0), (0, 0)])
    n_vertices = st.number_input("Number of Vertices", min_value=3, max_value=20, value=_safe_int(len(default_verts_saved), 4, 3, 20), step=1, key="pc_nverts")
    default_verts = default_verts_saved + [(0, 0)] * max(0, int(n_vertices) - len(default_verts_saved))

    vertices = []
    for i in range(n_vertices):
        dv = default_verts[i] if i < len(default_verts) else (0, 0)
        c1, c2 = st.columns(2)
        with c1:
            x = st.number_input(f"P{i+1} X (mm)", value=float(dv[0]), step=100.0, key=f"vx_{i}", format="%.0f")
        with c2:
            y = st.number_input(f"P{i+1} Y (mm)", value=float(dv[1]), step=100.0, key=f"vy_{i}", format="%.0f")
        vertices.append((x, y))
    
    inputs["vertices"] = vertices

    st.markdown("<div class='section-header'>🖼️ Shape Preview</div>", unsafe_allow_html=True)
    is_valid, val_msg = validate_polygon(vertices)

    if is_valid and SHAPELY_AVAILABLE:
        outer_poly = Polygon(vertices)
        area_mm2 = outer_poly.area
        perimeter_mm = outer_poly.length
        inner_poly, inner_err = create_inner_polygon(outer_poly, side_cover)

        col_plot, col_metrics = st.columns([2, 1])
        with col_plot:
            fig = plot_polygon_with_bars(vertices, inner_polygon=inner_poly, title=f"Pile Cap Shape — {inputs['pilecap_mark']}")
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
            inputs["inner_err"] = inner_err
    else:
        if not is_valid:
            st.error(f"❌ Invalid polygon: {val_msg}")
            inputs["poly_err"] = val_msg
        if not SHAPELY_AVAILABLE:
            st.error("❌ Shapely is not installed. Run: `pip install shapely`")
            inputs["poly_err"] = "Shapely not installed"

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
                        value=_safe_int(saved_grp.get("spacing_mm", grp_meta["default_spacing"]), grp_meta["default_spacing"], 50, 500),
                        step=25,
                        key=f"rb_sp_{grp_key}",
                    )
                with rc2:
                    bend = st.number_input(
                        "U-shape Extension per Side (mm)",
                        min_value=0,
                        max_value=5000,
                        value=_safe_int(saved_grp.get("u_shape_bend_per_side_mm", 0), 0, 0, 5000),
                        step=50,
                        key=f"rb_bend_{grp_key}",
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
    inputs["reinforcement_inputs"] = rebar_inputs

    st.markdown("<div class='section-header'>🔗 Binder Settings</div>", unsafe_allow_html=True)
    binder_saved = edit_pc.get("binder_inputs", {})
    bnd_en = st.checkbox("Enable Binders", value=binder_saved.get("enable", True), key="bnd_en")
    binder_inputs = {"enable": bnd_en}
    if bnd_en:
        b1, b2 = st.columns(2)
        with b1:
            saved_bnd_dia = binder_saved.get("diameter_mm", 12)
            bnd_dia = st.selectbox("Binder Diameter (mm)", DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(saved_bnd_dia) if saved_bnd_dia in DIAMETER_OPTIONS else DIAMETER_OPTIONS.index(12), key="bnd_dia")
            bnd_sp = st.number_input("Binder Spacing Along Depth (mm)", min_value=50, max_value=500, value=_safe_int(binder_saved.get("spacing_mm", 150), 150, 50, 500), step=25, key="bnd_sp")
        with b2:
            bnd_lap_mult = st.number_input("Binder Lap Multiplier (×D)", min_value=10, max_value=100, value=_safe_int(binder_saved.get("lap_multiplier", 50), 50, 10, 100), step=5, key="bnd_lap")
            bnd_extra = st.number_input("Additional Allowance (mm)", min_value=0, value=_safe_int(binder_saved.get("additional_allowance_mm", 0), 0, 0), step=50, key="bnd_extra")
        binder_inputs.update({
            "diameter_mm": bnd_dia,
            "spacing_mm": bnd_sp,
            "lap_multiplier": bnd_lap_mult,
            "additional_allowance_mm": bnd_extra,
        })
    inputs["binder_inputs"] = binder_inputs

    st.markdown("<div class='section-header'>🪑 Chair Settings</div>", unsafe_allow_html=True)
    chair_saved = edit_pc.get("chair_inputs", {})
    chr_en = st.checkbox("Enable Chairs", value=chair_saved.get("enable", True), key="chr_en")
    chair_inputs = {"enable": chr_en}
    if chr_en:
        _bot_dia = rebar_inputs.get("bottom_x", {}).get("diameter_mm", 0) or rebar_inputs.get("bottom_y", {}).get("diameter_mm", 0) or 20
        _top_dia = rebar_inputs.get("top_x", {}).get("diameter_mm", 0) or rebar_inputs.get("top_y", {}).get("diameter_mm", 0) or 12
        auto_chair_height = max(int(inputs["depth_mm"]) - int(bottom_cover) - int(top_cover) - int(_bot_dia) - int(_top_dia), 0)

        st.markdown(f"<div class='info-box'>Auto Chair Height = {auto_chair_height} mm</div>", unsafe_allow_html=True)

        use_override = st.checkbox("Override chair height manually", value=chair_saved.get("override_height", False), key="chr_override")
        if use_override:
            chr_height = st.number_input("Manual Chair Height (mm)", min_value=1, value=_safe_int(chair_saved.get("height_mm", max(auto_chair_height, 100)), max(auto_chair_height, 100), 1), step=25, key="chr_h_manual")
        else:
            chr_height = auto_chair_height

        ch1, ch2 = st.columns(2)
        with ch1:
            saved_chr_dia = chair_saved.get("diameter_mm", 12)
            chr_dia = st.selectbox("Chair Diameter (mm)", DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(saved_chr_dia) if saved_chr_dia in DIAMETER_OPTIONS else DIAMETER_OPTIONS.index(12), key="chr_dia")
            chr_density = st.number_input("Chair Density (per m²)", min_value=0.1, value=max(0.1, float(chair_saved.get("density_per_m2", 1.0))), step=0.5, key="chr_dens")
        with ch2:
            chr_top = st.number_input("Chair Top Horizontal Length (mm)", min_value=0, value=_safe_int(chair_saved.get("top_length_mm", 300), 300, 0), step=50, key="chr_top")
            chr_leg = st.number_input("Chair Leg Length (mm)", min_value=0, value=_safe_int(chair_saved.get("leg_length_mm", 300), 300, 0), step=50, key="chr_leg")

        chair_inputs.update({
            "diameter_mm": chr_dia,
            "density_per_m2": chr_density,
            "height_mm": chr_height,
            "top_length_mm": chr_top,
            "leg_length_mm": chr_leg,
            "override_height": use_override,
        })
    inputs["chair_inputs"] = chair_inputs

    st.markdown("<div class='section-header'>🧱 RMC (Concrete) Settings</div>", unsafe_allow_html=True)
    rmc_saved = edit_pc.get("rmc_inputs", {})
    rmc_en = st.checkbox("Enable RMC Calculation", value=rmc_saved.get("enable", True), key="rmc_en")
    inputs["rmc_inputs"] = {"enable": rmc_en}

    return inputs
