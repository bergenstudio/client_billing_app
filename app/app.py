from __future__ import annotations

import streamlit as st

from ui import boot_app


boot_app("Local Estimates Reconciliation")

st.title("Local Estimates Reconciliation App")
st.write(
    "Track client/project estimates, actual purchases, manual matching, and reconciliation from one local Streamlit app."
)

st.markdown(
    """
    Use the pages in the sidebar to:
    - create clients and projects
    - manage estimate items
    - record actual purchases and match them to estimate lines
    - review reconciliation results
    - export reports as CSV
    """
)
