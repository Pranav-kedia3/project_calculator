import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from core.project_manager import auto_save_if_active
from common.tmt import DIAMETER_OPTIONS, CONCRETE_GRADE_OPTIONS
from modules.pile.models import get_default_pile
from modules.pile.calculator import calculate_pile_item
from common.edit_state import enter_edit_mode, clear_widget_state, hydrate_widget_state
from common.delete_confirm import confirm_delete_dialog
from core.summary_ui import render_module_summary_section

def build_pile_edit_mapping(record: dict, index: int) -> dict:
    """
    Build widget-key mapping for editing a saved pile record.
    Keys MUST match the exact key= values used in the pile form widgets.
    """
    # Support both nested {"inputs": {...}} and flat/legacy records
    inp = record.get("inputs", None) or record

    return {
        # --- Identification (keys: p_mark, p_qty, p_conc) ---
        "p_mark": record.get("pile_mark") or record.get("mark") or f"Pile {index + 1}",
        "p_qty":  int(record.get("quantity") or record.get("pile_qty") or 1),
        "p_conc": inp.get("concrete_grade") or record.get("concrete_grade") or "M30",

        # --- Pile Information (keys: p_depth, p_dia, p_buf) ---
        "p_depth": float(inp.get("pile_depth", 5000.0)),
        "p_dia":   float(inp.get("pile_dia",   600.0)),
        "p_buf":   float(inp.get("pile_buffer", 75.0)),

        # --- Vertical TMT (keys: p_v_qty, p_v_thk, p_v_lap) ---
        "p_v_qty": int(inp.get("vertical",     8)),
        "p_v_thk": int(inp.get("vertical_thk", 12)),
        "p_v_lap": int(inp.get("overlap",       40)),

        # --- Stiffener (keys: p_s_cc, p_s_thk) ---
        "p_s_cc":  float(inp.get("stiffener_cc",  150.0)),
        "p_s_thk": int(inp.get("stiffener_thk",  8)),

        # --- Ring 1 (keys: p_r1_h, p_r1_cc, ring1_thk) ---
        "p_r1_h":   float(inp.get("in_ring_1_hgt", inp.get("pile_depth", 5000.0))),
        "p_r1_cc":  float(inp.get("in_ring_1_cc",  100.0)),
        "ring1_thk": int(inp.get("in_ring_1_thk", 8)),

        # --- Ring 2 (keys: p_r2_cc, ring2_thk) ---
        "p_r2_cc":  float(inp.get("in_ring_2_cc",  150.0)),
        "ring2_thk": int(inp.get("in_ring_2_thk", 8)),
    }

def normalize_pile_record(pile: dict, index: int) -> dict:
    pile = dict(pile)

    if "pile_mark" not in pile or not pile.get("pile_mark"):
        pile["pile_mark"] = (
            pile.get("mark")
            or pile.get("name")
            or pile.get("pile_name")
            or f"Pile {index + 1}"
        )

    pile.setdefault("inputs", {})
    pile.setdefault("bbs_rows", [])
    pile.setdefault("total_steel_kg", 0)
    pile.setdefault("total_rmc_m3", 0)

    return pile

def render_pile_page():
    st.markdown("## 🏗️ Pile Module")

    # 1. Show existing piles
    if st.session_state.piles:
        st.session_state.piles = [
            normalize_pile_record(p, i)
            for i, p in enumerate(st.session_state.piles)
        ]
        st.markdown("### 📦 Saved Pile Types")
        summary_rows = []
        for p in st.session_state.piles:
            inp = p.get("inputs", {})
            summary_rows.append({
                "Pile Mark": p.get("pile_mark", ""),
                "Quantity": p.get("quantity", 1),
                "Depth (mm)": inp.get("pile_depth", 0),
                "Diameter (mm)": inp.get("pile_dia", 0),
                "Total Steel (kg)": round(p.get("total_steel_kg", 0), 2),
                "Total RMC (m³)": round(p.get("total_rmc_m3", 0), 3)
            })
        
        display_df = pd.DataFrame(summary_rows)
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        col_manage, col_reset = st.columns([2, 2])
        with col_manage:
            marks_available = [p.get("pile_mark", f"Pile {i+1}") for i, p in enumerate(st.session_state.piles)]
            manage_mark = st.selectbox("Select Pile to Manage", marks_available, key="manage_mark_pile")
            selected_index = marks_available.index(manage_mark)

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("✏️ Edit", key="btn_edit_pile", use_container_width=True):
                    selected_record = st.session_state.piles[selected_index]
                    st.session_state["editing_pile_index"] = selected_index
                    mapping = build_pile_edit_mapping(selected_record, selected_index)
                    hydrate_widget_state(mapping)
                    st.rerun()
            with c2:
                if st.button("📄 Duplicate", key="btn_duplicate_pile", use_container_width=True):
                    dup_p = st.session_state.piles[selected_index].copy()
                    dup_p["pile_mark"] = dup_p.get("pile_mark", f"Pile {selected_index + 1}") + "_Copy"
                    st.session_state.piles.append(dup_p)
                    auto_save_if_active()
                    st.success(f"Duplicated as {dup_p['pile_mark']}")
                    st.rerun()
            with c3:
                if st.button("🗑️ Delete", key="btn_delete_pile", use_container_width=True):
                    def _do_delete_pile():
                        if st.session_state.editing_pile_index == selected_index:
                            st.session_state.editing_pile_index = None
                        elif st.session_state.editing_pile_index is not None and st.session_state.editing_pile_index > selected_index:
                            st.session_state.editing_pile_index -= 1
                        st.session_state.piles.pop(selected_index)
                        auto_save_if_active()
                        st.success(f"Deleted pile type: {manage_mark}")

                    confirm_delete_dialog(
                        item_label=f"Pile '{manage_mark}'",
                        required_phrase="Delete",
                        on_confirm=_do_delete_pile,
                        key_prefix="del_pile_item",
                    )
        with col_reset:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("⚠️ Delete All Piles", key="btn_reset_pile"):
                def _do_reset_pile():
                    st.session_state.piles = []
                    st.session_state.editing_pile_index = None
                    auto_save_if_active()
                    st.success("Piles cleared.")

                confirm_delete_dialog(
                    item_label="ALL saved Piles",
                    required_phrase="Delete All",
                    on_confirm=_do_reset_pile,
                    key_prefix="del_pile_all",
                )
    else:
        st.info("No pile types saved yet. Use the form below to add your first pile type.")

    st.markdown("---")

    # 2. Input form
    _render_pile_form()

    # 3. Individual Analysis
    if st.session_state.piles:
        st.markdown("## 🔍 Individual Pile Analysis")
        for p in st.session_state.piles:
            mark = p.get("pile_mark", "")
            with st.expander(f"📊 Analysis — {mark} (×{p.get('quantity', 1)})", expanded=False):
                calc = p.get("calculated", {})
                
                # Summary Section
                with st.container():
                    st.markdown("<h3 style='color:#4ECDC4;'>📊 Summary</h3>", unsafe_allow_html=True)
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        st.metric("Total Rebar Required", f"{p.get('total_steel_kg')} kg")
                    with c2:
                        st.metric("RMC per Pile", f"{calc.get('pile_rmc')} m³")
                        st.metric("Total RMC Required", f"{calc.get('total_rmc')} m³")
                    with c3:
                        st.metric("Number of Piles", f"{p.get('quantity')}")
                        st.metric("Total Rings", f"{int(calc.get('in_ring_qty_total', 0))}")
                    st.markdown("---")

                # Detailed Calculations
                with st.container():
                    st.markdown("<h4 style='color:#FF6B6B;'>📐 Detailed Calculations</h4>", unsafe_allow_html=True)
                    inp = p.get("inputs", {})
                    st.markdown("<b>Vertical TMT Details</b>", unsafe_allow_html=True)
                    st.write(f"• Overlapping: {calc.get('overlap_cal')} mm")
                    st.write(f"• Per TMT length running meter: {calc.get('len_of_tmt')} m")
                    st.write(f"• Total running meter: {calc.get('running_m_total')} m")
                    st.write(f"• Total vertical rebar requirement: **{calc.get('vertical_tmt_kg')} kg** ({inp.get('vertical_thk')}mm)")
                    
                    st.markdown("<b>Stiffener Details</b>", unsafe_allow_html=True)
                    st.write(f"• Stiffener radius: {calc.get('stiffener_radius', 0):.2f} mm")
                    st.write(f"• Stiffener length: {calc.get('stiffener_len')} m")
                    st.write(f"• Number of stiffener rings: {calc.get('stiffener_qty')} nos.")
                    st.write(f"• Total running meter: {calc.get('stiffener_rm_total')} m")
                    st.write(f"• Total stiffener rebar requirement: **{calc.get('stiffener_tmt_kg')} kg** ({inp.get('stiffener_thk')}mm)")
                    
                    st.markdown("<b>Ring Details</b>", unsafe_allow_html=True)
                    st.write(f"• Ring 1 length: {calc.get('in_ring_1_len')} m")
                    st.write(f"• Ring 1 rebar requirement: **{calc.get('in_ring_1_tmt_kg')} kg** ({inp.get('in_ring_1_thk')}mm)")
                    if inp.get("pile_depth", 0) > inp.get("in_ring_1_hgt", 0):
                        st.write(f"• Ring 2 running meter: {calc.get('in_ring_2_rm_total')} m")
                        st.write(f"• Ring 2 rebar requirement: **{calc.get('in_ring_2_tmt_kg')} kg** ({inp.get('in_ring_2_thk')}mm)")
                    st.markdown("---")

                # Visual Summary
                with st.container():
                    st.markdown("<h4 style='color:#96CEB4;'>📈 Visual Summary</h4>", unsafe_allow_html=True)
                    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5), facecolor="#1a1a2e")
                    
                    # TMT Distribution Pie Chart
                    labels = ['Vertical TMT', 'Stiffener', 'Rings']
                    sizes = [calc.get("vertical_tmt_kg", 0), calc.get("stiffener_tmt_kg", 0), calc.get("total_inner_ring_tmt", 0)]
                    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1']
                    explode = (0.05, 0.05, 0.05)
                    ax1.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
                            shadow=True, startangle=90, textprops={'color': '#ccccee'})
                    ax1.set_title('TMT Distribution by Component', color="#ffffff")
                    
                    # Bar chart for TMT sizes
                    components = ['Vertical', 'Stiffener', 'Ring 1']
                    quantities = [calc.get("vertical_tmt_kg", 0), calc.get("stiffener_tmt_kg", 0), calc.get("in_ring_1_tmt_kg", 0)]
                    if inp.get("pile_depth", 0) > inp.get("in_ring_1_hgt", 0):
                        components.append('Ring 2')
                        quantities.append(calc.get("in_ring_2_tmt_kg", 0))
                    bars = ax2.bar(components, quantities, color=['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4'])
                    ax2.set_ylabel('Quantity (kg)', color="#ffffff")
                    ax2.set_title('TMT Requirements by Component', color="#ffffff")
                    ax2.set_xlabel('Component', color="#ffffff")
                    ax2.tick_params(colors="#aaaacc")
                    for bar_obj in bars:
                        height = bar_obj.get_height()
                        ax2.text(bar_obj.get_x() + bar_obj.get_width()/2., height,
                                f'{height:.1f} kg', ha='center', va='bottom', color="#ffffff")
                    
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)

# ── Main form renderer ────────────────────────────────────────────────────────

def _render_pile_form() -> None:
    is_editing = st.session_state.get("editing_pile_index") is not None
    edit_p = None
    
    if is_editing:
        idx = st.session_state.editing_pile_index
        if idx < len(st.session_state.piles):
            edit_p = st.session_state.piles[idx]
        else:
            st.session_state.editing_pile_index = None
            is_editing = False
    
    if not is_editing:
        edit_p = get_default_pile()

    # Support both nested {"inputs":{...}} and flat/legacy pile records
    inp = edit_p.get("inputs", None) or edit_p

    expander_title = f"✏️ Edit Pile Type: {edit_p.get('pile_mark')}" if is_editing else "➕ Add New Pile Type"

    with st.expander(expander_title, expanded=True):
        pc_top1, pc_top2, pc_top3 = st.columns(3)
        with pc_top1:
            p_mark = st.text_input("Pile Mark", value=edit_p.get("pile_mark", "Pile-1"), key="p_mark")
        with pc_top2:
            quantity = st.number_input("Number of piles (qty)", min_value=1, value=int(edit_p.get("quantity", 1)), step=1, key="p_qty")
        with pc_top3:
            saved_p_conc = inp.get("concrete_grade") or edit_p.get("concrete_grade") or "M30"
            p_conc_idx = CONCRETE_GRADE_OPTIONS.index(saved_p_conc) if saved_p_conc in CONCRETE_GRADE_OPTIONS else CONCRETE_GRADE_OPTIONS.index("M30")
            concrete_grade = st.selectbox("Concrete Grade", CONCRETE_GRADE_OPTIONS, index=p_conc_idx, key="p_conc")
        
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("📊 Pile Information")
            pile_depth = st.number_input("Depth of pile (mm)", min_value=100.0, value=float(inp.get("pile_depth", 5000.0)), step=100.0, key="p_depth")
            pile_dia = st.number_input("Diameter of pile (mm)", min_value=100.0, value=float(inp.get("pile_dia", 600.0)), step=50.0, key="p_dia")
            pile_buffer = st.number_input("Space between bore and rebar cage (one side, mm)", min_value=0.0, value=float(inp.get("pile_buffer", 75.0)), step=5.0, key="p_buf")

        with col2:
            st.subheader("🔧 Vertical TMT Information")
            vertical = st.number_input("Number of vertical TMT", min_value=1, value=int(inp.get("vertical", 8)), step=1, key="p_v_qty")
            vertical_thk = st.selectbox("Vertical TMT thickness (mm)", options=DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(inp.get("vertical_thk", 12)) if inp.get("vertical_thk", 12) in DIAMETER_OPTIONS else 3, key="p_v_thk")
            overlap = st.number_input("Vertical TMT overlap (number only)", min_value=0, value=int(inp.get("overlap", 40)), step=1, key="p_v_lap")

        st.markdown("---")
        col3, col4 = st.columns(2)
        with col3:
            st.subheader("⭕ Stiffener Information")
            stiffener_cc = st.number_input("Stiffener C/C distance (mm)", min_value=50.0, value=float(inp.get("stiffener_cc", 150.0)), step=10.0, key="p_s_cc")
            stiffener_thk = st.selectbox("Stiffener TMT thickness (mm)", options=DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(inp.get("stiffener_thk", 8)) if inp.get("stiffener_thk", 8) in DIAMETER_OPTIONS else 1, key="p_s_thk")

        with col4:
            st.subheader("💍 Ring 1 Information")
            in_ring_1_hgt = st.number_input("Ring 1 height (mm)", min_value=100.0, value=float(inp.get("in_ring_1_hgt", 2000.0)), step=100.0, key="p_r1_h")
            in_ring_1_cc = st.number_input("Ring 1 C/C distance (mm)", min_value=50.0, value=float(inp.get("in_ring_1_cc", 100.0)), step=10.0, key="p_r1_cc")
            in_ring_1_thk = st.selectbox("Ring 1 TMT thickness (mm)", options=DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(inp.get("in_ring_1_thk", 8)) if inp.get("in_ring_1_thk", 8) in DIAMETER_OPTIONS else 1, key="ring1_thk")

        if pile_depth > in_ring_1_hgt:
            st.subheader("💍 Ring 2 Information")
            col5, col6 = st.columns(2)
            with col5:
                in_ring_2_cc = st.number_input("Ring 2 C/C distance (mm)", min_value=50.0, value=float(inp.get("in_ring_2_cc", 150.0)), step=10.0, key="p_r2_cc")
            with col6:
                in_ring_2_thk = st.selectbox("Ring 2 TMT thickness (mm)", options=DIAMETER_OPTIONS, index=DIAMETER_OPTIONS.index(inp.get("in_ring_2_thk", 8)) if inp.get("in_ring_2_thk", 8) in DIAMETER_OPTIONS else 1, key="ring2_thk")
        else:
            in_ring_2_cc = 0.0
            in_ring_2_thk = 8

        st.markdown("---")
        col_calc, col_clear = st.columns(2)
        with col_calc:
            btn_label = "✅ Update Pile Type" if is_editing else "✅ Calculate & Save Pile Type"
            calc_btn = st.button(btn_label, key="btn_calc_pile", type="primary")
        with col_clear:
            clear_btn_label = "❌ Cancel Edit" if is_editing else "🔄 Clear Form"
            clear_btn = st.button(clear_btn_label, key="btn_clear_pile")

        if clear_btn:
            if is_editing:
                st.session_state.editing_pile_index = None
            clear_widget_state("p_")
            clear_widget_state("ring")
            st.rerun()

        if calc_btn:
            errors = []
            if not p_mark.strip():
                errors.append("Pile mark cannot be empty.")
            if any(p.get("pile_mark") == p_mark.strip() for i, p in enumerate(st.session_state.piles) if not (is_editing and i == st.session_state.editing_pile_index)):
                errors.append(f"Pile mark '{p_mark}' already exists. Please choose a unique mark.")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                try:
                    record = {
                        "pile_mark": p_mark.strip(),
                        "quantity": quantity,
                        "inputs": {
                            "concrete_grade": concrete_grade,
                            "pile_depth": pile_depth,
                            "pile_dia": pile_dia,
                            "pile_buffer": pile_buffer,
                            "vertical": vertical,
                            "vertical_thk": vertical_thk,
                            "overlap": overlap,
                            "stiffener_cc": stiffener_cc,
                            "stiffener_thk": stiffener_thk,
                            "in_ring_1_hgt": in_ring_1_hgt,
                            "in_ring_1_cc": in_ring_1_cc,
                            "in_ring_1_thk": in_ring_1_thk,
                            "in_ring_2_cc": in_ring_2_cc,
                            "in_ring_2_thk": in_ring_2_thk,
                        }
                    }
                    result = calculate_pile_item(record)
                    if is_editing:
                        st.session_state.piles[st.session_state.editing_pile_index] = result
                        st.session_state.editing_pile_index = None
                        st.success(f"✅ Pile Type **{p_mark}** updated successfully!")
                    else:
                        st.session_state.piles.append(result)
                        st.success(f"✅ Pile Type **{p_mark}** calculated and saved!")
                    clear_widget_state("p_")
                    clear_widget_state("ring")
                    auto_save_if_active()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Calculation error: {e}")

    render_module_summary_section("pile", "piles")
