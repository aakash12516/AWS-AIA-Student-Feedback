import streamlit as st
from datetime import datetime

SAMPLE_FEEDBACK = [
    {"name": "John Doe", "email": "john@example.com", "course": "Python 101", "rating": 5, "feedback": "Great course!"},
    {"name": "Jane Smith", "email": "jane@example.com", "course": "Data Science", "rating": 4, "feedback": "Very informative"},
    {"name": "Bob Johnson", "email": "bob@example.com", "rating": 3, "course": "Web Development", "feedback": "Could be better"},
]

def initialize_session_state():
    import os, json
    # Restore authentication and last tab if not already set
    if 'authenticated' not in st.session_state or not st.session_state.authenticated:
        token_path = 'auth_token.json'
        if os.path.exists(token_path):
            try:
                with open(token_path, 'r') as f:
                    user = json.load(f)
                st.session_state.authenticated = True
                st.session_state.firebase_user = user
                st.session_state.username = user.get('email', '')
                # Only restore last tab if not already set
                if 'current_page' not in st.session_state or st.session_state.current_page == 'login':
                    last_tab = 'dashboard'
                    tab_path = 'last_tab.json'
                    if os.path.exists(tab_path):
                        try:
                            with open(tab_path, 'r') as tf:
                                last_tab = json.load(tf).get('current_page', 'dashboard')
                        except Exception:
                            last_tab = 'dashboard'
                    st.session_state.current_page = last_tab
            except Exception:
                st.session_state.authenticated = False
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 'login'
    if 'username' not in st.session_state:
        st.session_state.username = ''
    if 'feedback_data' not in st.session_state:
        st.session_state.feedback_data = SAMPLE_FEEDBACK
