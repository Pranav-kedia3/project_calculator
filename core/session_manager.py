import streamlit as st
from datetime import date
from config import DEFAULT_WASTAGE_PERCENT

def initialize_session_state():
    if "pilecaps" not in st.session_state:
        st.session_state.pilecaps = []

    if "piles" not in st.session_state:
        st.session_state.piles = []

    if "slabs" not in st.session_state:
        st.session_state.slabs = []

    if "columns_list" not in st.session_state:
        st.session_state.columns_list = []

    if "lift_walls_list" not in st.session_state:
        st.session_state.lift_walls_list = []

    if "beams_list" not in st.session_state:
        st.session_state.beams_list = []

    if "editing_pilecap_index" not in st.session_state:
        st.session_state.editing_pilecap_index = None

    if "editing_pile_index" not in st.session_state:
        st.session_state.editing_pile_index = None

    if "editing_slab_index" not in st.session_state:
        st.session_state.editing_slab_index = None

    if "editing_column_index" not in st.session_state:
        st.session_state.editing_column_index = None

    if "editing_lift_index" not in st.session_state:
        st.session_state.editing_lift_index = None

    if "editing_regular_beam_index" not in st.session_state:
        st.session_state.editing_regular_beam_index = None

    if "editing_plinth_beam_index" not in st.session_state:
        st.session_state.editing_plinth_beam_index = None

    if "editing_tie_beam_index" not in st.session_state:
        st.session_state.editing_tie_beam_index = None

    if "current_project_name" not in st.session_state:
        st.session_state.current_project_name = ""

    if "current_project_path" not in st.session_state:
        st.session_state.current_project_path = None

    if "save_as_confirm" not in st.session_state:
        st.session_state.save_as_confirm = False

    if "project_info" not in st.session_state:
        st.session_state.project_info = {
            "project_name": "",
            "client": "",
            "prepared_by": "",
            "date": date.today(),
            "wastage_pct": DEFAULT_WASTAGE_PERCENT,
        }
