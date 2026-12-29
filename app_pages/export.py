import streamlit as st

from regintel360.checks import table_names
from regintel360.export import RESULT_VIEWS, export_workbook
from regintel360.manifest import baseline_version
from regintel360.ui import open_database, page_header

page_header("Export", "Download the project data as an Excel file. Every row carries its data label.",
            "PUBLIC_EVIDENCE", "SIMULATED", "PROJECT_ASSUMPTION")
conn = open_database()

names = table_names(conn)
chosen = st.multiselect("Tables", names, placeholder=f"All {len(names)} tables")
st.write(f"The file starts with an About sheet, then {len(chosen) or len(names)} "
         f"{'table' if len(chosen) == 1 else 'tables'}, then {len(RESULT_VIEWS)} sheets with calculated results.")
st.download_button("Download Excel file", export_workbook(conn, chosen),
                   file_name=f"RegIntel360_export_v{baseline_version()}.xlsx", type="primary", icon=":material/download:",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
