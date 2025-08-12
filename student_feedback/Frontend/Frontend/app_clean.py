# ---------------- app_clean.py ----------------
import streamlit as st
import sys, os

# Add project root for backend imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

# Streamlit config
st.set_page_config(
    page_title="Feedback Analysis System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Import modules
from modules.css_utils import load_css
from modules.session_utils import initialize_session_state
from modules.navbar import navbar
from modules.login import login_page
from modules.dashboard import dashboard_page
from modules.upload import upload_feedback_page  
from modules.reports import view_reports_page    

def main():
    initialize_session_state()
    load_css()

    # Default page → login
    if "current_page" not in st.session_state:
        st.session_state.current_page = "login"
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        login_page()
    else:
        navbar()
        if st.session_state.current_page == "dashboard":
            dashboard_page()
        elif st.session_state.current_page == "upload":
            upload_feedback_page()
        elif st.session_state.current_page == "reports":
            view_reports_page()
        else:
            st.session_state.current_page = "dashboard"
            st.rerun()

if __name__ == "__main__":
    main()
