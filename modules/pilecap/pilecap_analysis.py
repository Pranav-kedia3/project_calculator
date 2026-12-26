import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from modules.pilecap.pilecap_tables import get_bbs_dataframe, get_diameter_summary_dataframe
from geometry.polygon import Polygon, create_inner_polygon, SHAPELY_AVAILABLE
from geometry.plotting import plot_polygon_with_bars

def get_pilecap_summary_metrics(pc: dict) -> dict:
    rep_qty = pc.get("repetition_qty", 1)
    if "total_rmc_m3" in pc:
        total_rmc_m3 = round(pc["total_rmc_m3"], 3)
        rmc_per_cap = round(total_rmc_m3 / rep_qty, 3) if rep_qty else 0.0
    elif pc.get("rmc_inputs", {}).get("enable", False):
        area_m2 = pc.get("area_mm2", 0) / 1_000_000
        depth_m = pc.get("depth_mm", 0) / 1000
        rmc_per_cap = round(area_m2 * depth_m, 3)
        total_rmc_m3 = round(area_m2 * depth_m * rep_qty, 3)
    else:
        rmc_per_cap = 0.0
        total_rmc_m3 = 0.0

    bbs_rows = pc.get("bbs_rows", [])
    total_weight = sum(r.get("total_weight_kg", 0) for r in bbs_rows)

    return {
        "pilecap_mark": pc.get("pilecap_mark", ""),
        "repetition_qty": rep_qty,
        "area_m2": round(pc.get("area_mm2", 0) / 1_000_000, 4),
        "perimeter_m": round(pc.get("perimeter_mm", 0) / 1000, 4),
        "steel_per_cap_kg": round(total_weight / rep_qty, 3) if rep_qty else 0,
        "total_steel_kg": round(total_weight, 3),
        "rmc_per_cap_m3": rmc_per_cap,
        "total_rmc_m3": total_rmc_m3,
    }

def render_pilecap_analysis(pilecaps: list):
    st.markdown("## 🔍 Individual Pile Cap Analysis")

    for pc in pilecaps:
        mark = pc.get("pilecap_mark", "")
        with st.expander(f"📊 Analysis — {mark} (×{pc.get('repetition_qty', 1)})", expanded=False):
            s = get_pilecap_summary_metrics(pc)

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

            if SHAPELY_AVAILABLE and "vertices" in pc:
                try:
                    outer_poly_i = Polygon(pc["vertices"])
                    inner_poly_i, _ = create_inner_polygon(outer_poly_i, pc.get("covers", {}).get("side", 75))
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

            tab_bbs, tab_ind, tab_binder, tab_chair, tab_dia = st.tabs(
                ["📋 Grouped BBS", "📏 Individual Bar Lengths", "🔗 Binder", "🪑 Chair", "📊 Diameter Summary"]
            )

            bbs_df = get_bbs_dataframe(pc.get("bbs_rows", []))

            with tab_bbs:
                if not bbs_df.empty:
                    st.dataframe(bbs_df, use_container_width=True, hide_index=True)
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
                            if len(bars) > 0:
                                min_len = min(b.get('cutting_length_mm', 0) for b in bars)
                                max_len = max(b.get('cutting_length_mm', 0) for b in bars)
                                avg_len = sum(b.get('cutting_length_mm', 0) for b in bars)/len(bars)
                                st.markdown(f"**{len(bars)} bars | Min: {min_len:.0f}mm | Max: {max_len:.0f}mm | Avg: {avg_len:.0f}mm**")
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
                dia_sum = get_diameter_summary_dataframe(pc.get("bbs_rows", []))
                if not dia_sum.empty:
                    st.dataframe(dia_sum, use_container_width=True, hide_index=True)
                    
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
