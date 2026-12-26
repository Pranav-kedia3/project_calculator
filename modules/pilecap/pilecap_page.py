import streamlit as st
import pandas as pd
from core.project_manager import auto_save_if_active
from modules.pilecap.pilecap_inputs import render_pilecap_inputs, build_pilecap_edit_mapping
from modules.pilecap.pilecap_calculations import calculate_single_pilecap
from modules.pilecap.pilecap_analysis import render_pilecap_analysis, get_pilecap_summary_metrics
from common.edit_state import enter_edit_mode, clear_widget_state
from common.delete_confirm import confirm_delete_dialog
from modules.pilecap.pilecap_schema import get_default_pilecap
from core.summary_ui import render_module_summary_section

def render_pilecap_page():
    st.markdown("## 🏗️ Pile Cap Module")
    
    # 1. Show existing pile caps
    if st.session_state.pilecaps:
        st.markdown("### 📦 Saved Pile Cap Types")
        summary_rows = []
        for pc in st.session_state.pilecaps:
            s = get_pilecap_summary_metrics(pc)
            summary_rows.append(s)
        
        display_df = pd.DataFrame(summary_rows)
        # Rename columns for nicer display if wanted, or just show as is
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        col_manage, col_reset = st.columns([2, 2])
        with col_manage:
            marks_available = [pc["pilecap_mark"] for pc in st.session_state.pilecaps]
            manage_mark = st.selectbox("Select Pile Cap to Manage", marks_available, key="manage_mark_pc")
            selected_index = marks_available.index(manage_mark)

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("✏️ Edit", key="btn_edit_pc", use_container_width=True):
                    mapping = build_pilecap_edit_mapping(st.session_state.pilecaps[selected_index])
                    st.session_state.editing_pilecap_index = selected_index
                    from common.edit_state import hydrate_widget_state
                    hydrate_widget_state(mapping)
                    st.rerun()
            with c2:
                if st.button("📄 Duplicate", key="btn_duplicate_pc", use_container_width=True):
                    dup_pc = st.session_state.pilecaps[selected_index].copy()
                    dup_pc["pilecap_mark"] = dup_pc["pilecap_mark"] + "_Copy"
                    st.session_state.pilecaps.append(dup_pc)
                    auto_save_if_active()
                    st.success(f"Duplicated as {dup_pc['pilecap_mark']}")
                    st.rerun()
            with c3:
                if st.button("🗑️ Delete", key="btn_delete_pc", use_container_width=True):
                    def _do_delete_pc():
                        if st.session_state.editing_pilecap_index == selected_index:
                            st.session_state.editing_pilecap_index = None
                        elif st.session_state.editing_pilecap_index is not None and st.session_state.editing_pilecap_index > selected_index:
                            st.session_state.editing_pilecap_index -= 1
                        st.session_state.pilecaps.pop(selected_index)
                        auto_save_if_active()
                        st.success(f"Deleted pile cap type: {manage_mark}")

                    confirm_delete_dialog(
                        item_label=f"Pile Cap '{manage_mark}'",
                        required_phrase="Delete",
                        on_confirm=_do_delete_pc,
                        key_prefix="del_pc_item",
                    )
        with col_reset:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("⚠️ Delete All Pile Caps", key="btn_reset_pc"):
                def _do_reset_pc():
                    st.session_state.pilecaps = []
                    st.session_state.editing_pilecap_index = None
                    auto_save_if_active()
                    st.success("Pile caps cleared.")

                confirm_delete_dialog(
                    item_label="ALL saved Pile Caps",
                    required_phrase="Delete All",
                    on_confirm=_do_reset_pc,
                    key_prefix="del_pc_all",
                )
    else:
        st.info("No pile cap types saved yet. Use the form below to add your first pile cap type.")

    st.markdown("---")

    # 2. Input form
    is_editing = st.session_state.editing_pilecap_index is not None
    edit_pc = {}
    if is_editing:
        if st.session_state.editing_pilecap_index < len(st.session_state.pilecaps):
            edit_pc = st.session_state.pilecaps[st.session_state.editing_pilecap_index]
        else:
            st.session_state.editing_pilecap_index = None
            is_editing = False
    
    if not is_editing:
        edit_pc = get_default_pilecap()

    expander_title = f"✏️ Edit Pile Cap Type: {edit_pc.get('pilecap_mark')}" if is_editing else "➕ Add New Pile Cap Type"

    with st.expander(expander_title, expanded=True):
        inputs = render_pilecap_inputs(edit_pc)

        st.markdown("---")
        col_calc, col_clear = st.columns(2)
        with col_calc:
            btn_label = "✅ Update Pile Cap Type" if is_editing else "✅ Calculate & Save Pile Cap Type"
            calc_btn = st.button(btn_label, key="btn_calc_pc", type="primary")
        with col_clear:
            clear_btn_label = "❌ Cancel Edit" if is_editing else "🔄 Clear Form"
            clear_btn = st.button(clear_btn_label, key="btn_clear_pc")

        if clear_btn:
            if is_editing:
                st.session_state.editing_pilecap_index = None
            clear_widget_state("pc_")
            clear_widget_state("v")
            clear_widget_state("rb_")
            clear_widget_state("bnd_")
            clear_widget_state("chr_")
            clear_widget_state("rmc_")
            st.rerun()

        if calc_btn:
            errors = []
            pc_mark = inputs.get("pilecap_mark", "").strip()
            
            if not pc_mark:
                errors.append("Pile cap mark cannot be empty.")
            if inputs.get("repetition_qty", 1) < 1:
                errors.append("Repetition quantity must be at least 1.")
            if any(pc["pilecap_mark"] == pc_mark for i, pc in enumerate(st.session_state.pilecaps) if not (is_editing and i == st.session_state.editing_pilecap_index)):
                errors.append(f"Pile cap mark '{pc_mark}' already exists. Please choose a unique mark.")

            if "poly_err" in inputs:
                errors.append(inputs["poly_err"])
            
            rebar_inputs = inputs.get("reinforcement_inputs", {})
            at_least_one_rebar = any(v.get("enable", False) for v in rebar_inputs.values())
            if not at_least_one_rebar:
                errors.append("At least one reinforcement group must be enabled.")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                try:
                    result = calculate_single_pilecap(inputs)
                    if is_editing:
                        st.session_state.pilecaps[st.session_state.editing_pilecap_index] = result
                        st.session_state.editing_pilecap_index = None
                        st.success(f"✅ Pile Cap Type **{inputs['pilecap_mark']}** updated successfully!")
                    else:
                        st.session_state.pilecaps.append(result)
                        st.success(f"✅ Pile Cap Type **{inputs['pilecap_mark']}** calculated and saved!")
                    clear_widget_state("pc_")
                    clear_widget_state("v")
                    clear_widget_state("rb_")
                    clear_widget_state("bnd_")
                    clear_widget_state("chr_")
                    clear_widget_state("rmc_")
                    auto_save_if_active()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Calculation error: {e}")

    # 3. Individual Analysis
    if st.session_state.pilecaps:
        render_pilecap_analysis(st.session_state.pilecaps)

    render_module_summary_section("pilecap", "pilecaps")
