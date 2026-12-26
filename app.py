import streamlit as st

from config import APP_NAME
from core.session_manager import initialize_session_state
from core.project_manager import render_project_sidebar
from core.router import render_module_router
from common.formatting import safe_filename

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for dark mode styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.main { background: linear-gradient(135deg, #0a0a1a 0%, #0d1b2a 50%, #0a0a1a 100%); }
.stApp { background: linear-gradient(135deg, #0a0a1a 0%, #0d1b2a 50%, #0a0a1a 100%); }
h1 { background: linear-gradient(90deg, #00d4ff, #7b2ff7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-weight: 700; font-size: 2.2rem !important; }
h2 { color: #00d4ff !important; font-weight: 600; border-bottom: 1px solid #1a2a4a; padding-bottom: 6px; }
h3 { color: #7bcfff !important; font-weight: 500; }
.metric-card { background: linear-gradient(135deg, #1a1a3e, #0f1a2e); border: 1px solid #2a3a5e; border-radius: 12px; padding: 16px; text-align: center; margin: 6px 0; }
.metric-value { font-size: 1.6rem; font-weight: 700; color: #00d4ff; }
.metric-label { font-size: 0.75rem; color: #8899bb; text-transform: uppercase; letter-spacing: 0.05em; }
.stButton > button { background: linear-gradient(90deg, #00d4ff, #7b2ff7); color: white; font-weight: 600; border: none; border-radius: 8px; padding: 0.5rem 1.5rem; transition: all 0.3s ease; width: 100%; }
.stButton > button:hover { transform: translateY(-2px); box-shadow: 0 8px 25px rgba(0,212,255,0.4); }
.danger-btn > button { background: linear-gradient(90deg, #ff4444, #cc2222) !important; }
.section-header { background: linear-gradient(90deg, rgba(0,212,255,0.1), rgba(123,47,247,0.05)); border-left: 3px solid #00d4ff; border-radius: 0 8px 8px 0; padding: 8px 14px; margin: 12px 0; color: #00d4ff; font-weight: 600; font-size: 0.95rem; }
.info-box { background: rgba(0,212,255,0.05); border: 1px solid rgba(0,212,255,0.2); border-radius: 8px; padding: 10px 14px; color: #aaccee; font-size: 0.85rem; margin: 6px 0; }
.warning-box { background: rgba(255,170,0,0.08); border: 1px solid rgba(255,170,0,0.3); border-radius: 8px; padding: 10px 14px; color: #ffcc66; font-size: 0.85rem; margin: 6px 0; }
label, .stTextInput label, .stNumberInput label, .stSelectbox label, .stTextArea label, .stDateInput label, .stCheckbox label, .stMultiSelect label, .stSlider label { color: #e0eaff !important; font-weight: 500 !important; }
[data-baseweb="select"] [data-testid="stMarkdownContainer"] p, [data-baseweb="select"] span { color: #e0eaff !important; }
div[data-testid="stExpander"] summary span p, div[data-testid="stExpander"] summary { color: #e0eaff !important; font-weight: 600 !important; }
.stMarkdown p { color: #ccd8ee; }
.stCheckbox span { color: #e0eaff !important; }
.stTabs [data-baseweb="tab"] p { color: #aabbdd !important; }
div[data-testid="stExpander"] { background: #0d1525; border: 1px solid #1a2a4a; border-radius: 10px; margin-bottom: 10px; }
.stTabs [data-baseweb="tab-list"] { background: #0d1525; border-radius: 8px; }
.stTabs [data-baseweb="tab"] { color: #8899bb; font-weight: 500; }
.stTabs [aria-selected="true"] { color: #00d4ff !important; font-weight: 700; }
/* ── General markdown / label text ─────────────────────── */
.stMarkdown p, .stMarkdown span, .stMarkdown li { color: #ccd8ee; }
div[data-testid="stMarkdownContainer"],
div[data-testid="stMarkdownContainer"] p,
div[data-testid="stMarkdownContainer"] span,
div[data-testid="stMarkdownContainer"] li { color: #ccd8ee !important; }
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] span { color: #eaf2ff !important; }
/* ── Metric tiles ───────────────────────────────────────── */
[data-testid="stMetricValue"] { color: #00d4ff !important; font-weight: 700 !important; }
[data-testid="stMetricLabel"] { color: #aabbdd !important; }
[data-testid="stMetricDelta"] { color: #eaf2ff !important; }
/* ── Expander header bar – blue by default ──────────────── */
div[data-testid="stExpander"] details summary {
    background: linear-gradient(90deg, #123a63, #0d2a4a) !important;
    color: #eaf2ff !important;
    border-radius: 8px 8px 0 0 !important;
    padding: 10px 14px !important;
}
div[data-testid="stExpander"] details summary:hover {
    background: linear-gradient(90deg, #1a4f88, #123a63) !important;
}
div[data-testid="stExpander"] details summary *,
div[data-testid="stExpander"] summary p,
div[data-testid="stExpander"] summary span { color: #eaf2ff !important; }
/* ── Checkbox / Toggle labels ───────────────────────────── */
.stCheckbox label, .stCheckbox span,
[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] span,
[data-testid="stToggle"] label, [data-testid="stToggle"] span { color: #eaf2ff !important; }
/* ── Tabs text ──────────────────────────────────────────── */
[data-baseweb="tab"] span { color: #aabbdd !important; }
/* ── Subheader / dataframe header text ─────────────────── */
.stDataFrame th, .stDataFrame td { color: #ccd8ee !important; }
</style>
""", unsafe_allow_html=True)

initialize_session_state()

# Global Header
st.markdown(f"# 🏗️ {APP_NAME}")
st.markdown("---")

# Project Information
with st.expander("📋 Project Information", expanded=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        proj_name = st.text_input("Project Name", value=st.session_state.project_info["project_name"], key="proj_name")
        client = st.text_input("Client / Site", value=st.session_state.project_info["client"], key="proj_client")
    with col2:
        prepared_by = st.text_input("Prepared By", value=st.session_state.project_info["prepared_by"], key="proj_prepared_by")
        proj_date = st.date_input("Date", value=st.session_state.project_info["date"], key="proj_date")
    with col3:
        wastage_pct = st.number_input("Default Wastage %", min_value=0.0, max_value=20.0, value=float(st.session_state.project_info["wastage_pct"]), step=0.5, key="proj_wastage")
        st.markdown("<div class='info-box'>Unit System: <b>mm</b> for geometry · <b>m</b> for length · <b>kg</b> for weight</div>", unsafe_allow_html=True)

    st.session_state.project_info.update({
        "project_name": proj_name,
        "client": client,
        "prepared_by": prepared_by,
        "date": proj_date,
        "wastage_pct": wastage_pct,
    })

render_project_sidebar()
render_module_router()

# Global Project Export Footer
st.markdown("---")


st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#445566; font-size:0.8rem; padding:10px 0;'>"
    "🏗️ Unified Project BOQ/BBS Calculator · Built with Streamlit"
    "</div>",
    unsafe_allow_html=True,
)
