import streamlit as st

def render_module_router():
    st.sidebar.markdown("---")
    st.sidebar.subheader("🧮 Calculator Module")

    module = st.sidebar.radio(
        "Select Module",
        ["Summary", "Pile", "Pile Cap", "Slab", "Columns", "Beams"],
        index=0,
    )

    if module == "Summary":
        from core.summary_ui import render_summary_page
        render_summary_page()
    elif module == "Pile Cap":
        from modules.pilecap.pilecap_page import render_pilecap_page
        render_pilecap_page()
    elif module == "Pile":
        from modules.pile.ui import render_pile_page
        render_pile_page()
    elif module == "Slab":
        from modules.slab.ui import render_slab_page
        render_slab_page()
    elif module == "Columns":
        from modules.column.ui import render_column_page
        render_column_page()
    elif module == "Beams":
        from modules.beam.ui import render_beam_page
        render_beam_page()
