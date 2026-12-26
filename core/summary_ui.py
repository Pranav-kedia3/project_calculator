import streamlit as st
import pandas as pd
from core.project_manager import build_project_data_from_session, project_has_exportable_data
from core.export_excel import create_project_excel_export, create_module_excel_export
from core.summary import (
    build_module_summary,
    build_diameter_summary,
    build_rmc_grade_summary,
    build_item_breakdown,
    build_steel_per_sqft_summary
)
from common.formatting import safe_filename


def _render_rmc_grade_view(rmc_df: pd.DataFrame, key_prefix: str, download_name: str = "rmc_grade_summary.csv"):
    """Render RMC grade-wise volume with Chart/Table view toggle and CSV download."""
    df_sorted = rmc_df.sort_values("Concrete Grade").reset_index(drop=True)
    c_view, c_dl = st.columns([2, 1])
    with c_view:
        view_mode = st.radio(
            "View",
            ["Chart", "Table"],
            horizontal=True,
            key=f"{key_prefix}_view",
            label_visibility="collapsed",
        )
    with c_dl:
        csv_bytes = df_sorted.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download CSV",
            data=csv_bytes,
            file_name=download_name,
            mime="text/csv",
            key=f"{key_prefix}_dl_csv",
            use_container_width=True,
        )

    if view_mode == "Table":
        st.dataframe(df_sorted, use_container_width=True, hide_index=True)
    else:
        st.bar_chart(df_sorted.set_index("Concrete Grade")["Total RMC (m³)"])

def render_summary_page():
    st.header("📊 Full Project Summary")
    
    project_data = build_project_data_from_session()
    
    if not project_has_exportable_data(project_data):
        st.warning("No saved project data available yet. Add items in any module first.")
        return
        
    mod_df = build_module_summary(project_data)
    dia_df = build_diameter_summary(project_data)
    rmc_df = build_rmc_grade_summary(project_data)
    sqft_df = build_steel_per_sqft_summary(project_data)
    item_df = build_item_breakdown(project_data)
    
    # KPI Cards
    if not mod_df.empty:
        total_items = mod_df["Total Items"].sum()
        total_steel = mod_df["Total Steel (kg)"].sum()
        total_rmc = mod_df["Total RMC (m³)"].sum()
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Items", f"{total_items}")
        c2.metric("Total Steel (kg)", f"{total_steel:,.2f}")
        c3.metric("Total Steel (MT)", f"{(total_steel/1000):,.2f}")
        c4.metric("Total RMC (m³)", f"{total_rmc:,.3f}")
        
        st.markdown("### Module-wise Summary Table")
        st.dataframe(mod_df, use_container_width=True)
        
        # Charts
        st.markdown("### Charts")
        ch1, ch2 = st.columns(2)
        with ch1:
            st.write("Steel by Module (kg)")
            st.bar_chart(mod_df.set_index("Module")["Total Steel (kg)"])
        with ch2:
            st.write("RMC by Module (m³)")
            st.bar_chart(mod_df.set_index("Module")["Total RMC (m³)"])
            
    # Diameter Wise
    if not dia_df.empty:
        st.markdown("---")
        st.markdown("### Diameter-wise TMT Summary")
        ch3, ch4 = st.columns([1, 1])
        with ch3:
            st.dataframe(dia_df, use_container_width=True)
        with ch4:
            st.write("TMT Diameter-wise Steel")
            # For charting, convert Diameter to string to avoid it being treated as a continuous metric
            chart_df = dia_df.copy()
            chart_df["Diameter (mm)"] = chart_df["Diameter (mm)"].astype(str) + " mm"
            st.bar_chart(chart_df.set_index("Diameter (mm)")["Total Weight (kg)"])
            
    # RMC Grade
    if not rmc_df.empty:
        st.markdown("---")
        st.markdown("### RMC Grade-wise Summary")
        ch5, ch6 = st.columns([1, 1])
        with ch5:
            st.dataframe(rmc_df, use_container_width=True)
        with ch6:
            st.write("RMC Grade-wise Volume")
            _render_rmc_grade_view(rmc_df, "proj_rmc", "project_rmc_grade_summary.csv")
            
    # Steel Per Sqft
    if not sqft_df.empty:
        st.markdown("---")
        st.markdown("### Steel Per Sq.ft Summary")
        ch7, ch8 = st.columns([1, 1])
        with ch7:
            st.dataframe(sqft_df, use_container_width=True)
        with ch8:
            st.write("Steel kg/sq.ft by Module")
            st.bar_chart(sqft_df.set_index("Module")["Steel (kg/sq.ft)"])
            
    # Item Breakdown
    if not item_df.empty:
        st.markdown("---")
        st.markdown("### Item Breakdown")
        st.dataframe(item_df, use_container_width=True)
        
    st.markdown("---")
    st.subheader("📥 Export Full Project Summary")
    
    _pname = (
        project_data.get("project_info", {}).get("project_name", "Project").strip() or
        st.session_state.current_project_name.strip() or
        "Project"
    )
    filename = f"{safe_filename(_pname)}_Full_Project_Summary.xlsx"
    
    excel_bytes = create_project_excel_export(project_data)
    st.download_button(
        label="Export Full Project Summary",
        data=excel_bytes,
        file_name=filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="btn_export_full_project",
    )

def render_module_summary_section(module_name: str, session_key: str):
    """Renders the cumulative analysis section for a specific module."""
    items = st.session_state.get(session_key, [])
    if not items:
        return
        
    st.markdown("---")
    with st.expander(f"📈 Cumulative {module_name.title()} Analysis", expanded=False):
        project_info = st.session_state.get("project_info", {})
        simulated_project = {
            "project_info": project_info,
            "items": {module_name: items}
        }
        
        mod_df = build_module_summary(simulated_project)
        dia_df = build_diameter_summary(simulated_project)
        rmc_df = build_rmc_grade_summary(simulated_project)
        
        # KPI Cards
        if not mod_df.empty:
            total_items = mod_df["Total Items"].sum()
            total_steel = mod_df["Total Steel (kg)"].sum()
            total_rmc = mod_df["Total RMC (m³)"].sum()
            
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Items", f"{total_items}")
            c2.metric("Total Steel (kg)", f"{total_steel:,.2f}")
            c3.metric("Total Steel (MT)", f"{(total_steel/1000):,.2f}")
            c4.metric("Total RMC (m³)", f"{total_rmc:,.3f}")
            
        st.markdown("### Charts")
        ch1, ch2 = st.columns(2)
        with ch1:
            if not dia_df.empty:
                st.write("TMT Diameter-wise Steel")
                chart_df = dia_df.copy()
                chart_df["Diameter (mm)"] = chart_df["Diameter (mm)"].astype(str) + " mm"
                st.bar_chart(chart_df.set_index("Diameter (mm)")["Total Weight (kg)"])
            else:
                st.write("No steel data available.")
        with ch2:
            if not rmc_df.empty:
                st.write("RMC Grade-wise Volume")
                _render_rmc_grade_view(rmc_df, f"mod_{module_name}_rmc", f"{module_name}_rmc_grade_summary.csv")
            else:
                st.write("No RMC data available.")
                
        st.markdown("---")
        _pname = project_info.get("project_name", "Project").strip() or st.session_state.get("current_project_name", "Project").strip()
        filename = f"{safe_filename(_pname)}_{module_name.title()}_Summary.xlsx"
        
        excel_bytes = create_module_excel_export(module_name, items, project_info)
        st.download_button(
            label=f"⬇️ Export {module_name.title()} Breakdown",
            data=excel_bytes,
            file_name=filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"btn_export_{module_name}",
        )
