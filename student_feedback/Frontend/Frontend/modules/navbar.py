import streamlit as st

def navbar():
    if st.session_state.authenticated:
        current_page = st.session_state.get('current_page', 'dashboard')
        st.markdown('<h1 class="title">Feedback Analysis System</h1>', unsafe_allow_html=True)
        col2, col3, col4, col5 = st.columns([1, 1, 1, 1])
        with col2:
            if st.button("Dashboard", key="nav_dashboard"):
                st.session_state.current_page = 'dashboard'
                st.rerun()
        with col3:
            if st.button("Upload", key="nav_upload"):
                st.session_state.current_page = 'upload'
                st.rerun()
        with col4:
            if st.button("Reports", key="nav_reports"):
                st.session_state.current_page = 'reports'
                st.rerun()
        with col5:
            if st.button("Logout", key="nav_logout"):
                import os
                # Delete persisted token and tab files on logout
                if os.path.exists('auth_token.json'):
                    os.remove('auth_token.json')
                if os.path.exists('last_tab.json'):
                    os.remove('last_tab.json')
                st.session_state.authenticated = False
                st.session_state.current_page = 'login'
                st.rerun()
        st.markdown("---")
