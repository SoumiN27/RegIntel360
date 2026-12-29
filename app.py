"""RegIntel 360: start with `streamlit run app.py`."""

import streamlit as st

from regintel360.manifest import PROJECT_ROOT, baseline_version

st.set_page_config(page_title="RegIntel 360", page_icon=str(PROJECT_ROOT / "assets/icon.svg"), layout="wide")
st.logo(PROJECT_ROOT / "assets/logo.svg", size="large", icon_image=PROJECT_ROOT / "assets/icon.svg")

page = st.navigation({
    "Start": [
        st.Page("app_pages/overview.py", title="Overview", icon=":material/dashboard:", default=True),
    ],
    "Regulatory basis": [
        st.Page("app_pages/evidence.py", title="Evidence", icon=":material/menu_book:"),
        st.Page("app_pages/classification.py", title="Classification", icon=":material/category:"),
    ],
    "Risk and design": [
        st.Page("app_pages/risk.py", title="Risk", icon=":material/warning:"),
        st.Page("app_pages/fmea.py", title="FMEA", icon=":material/table_chart:"),
        st.Page("app_pages/traceability.py", title="Traceability", icon=":material/account_tree:"),
    ],
    "Field and quality": [
        st.Page("app_pages/postmarket.py", title="Post-market", icon=":material/monitoring:"),
        st.Page("app_pages/capa.py", title="CAPA", icon=":material/assignment_late:"),
        st.Page("app_pages/readiness.py", title="Readiness and QMS", icon=":material/checklist:"),
    ],
    "Output": [
        st.Page("app_pages/export.py", title="Export", icon=":material/download:"),
    ],
}, expanded=True)

with st.sidebar:
    try:
        version = f"v{baseline_version()}"
    except OSError:
        version = "unknown"
    st.caption(f"Educational demonstrator for a fictional device, RI360-PIVC. Not a validated system. Baseline {version}.")

page.run()
