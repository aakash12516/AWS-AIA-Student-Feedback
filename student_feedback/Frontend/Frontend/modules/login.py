
import streamlit as st
import hashlib
import os
import json
try:
    import pyrebase
except ImportError:
    st.error("pyrebase is not installed. Please run 'pip install pyrebase4' in your terminal.")

def get_firebase():
    config = {
        "apiKey": "AIzaSyAGkLBv-8IUkfarXeVJR8Wzj2YDMgBBXbI",
        "authDomain": "student-feedback-ce274.firebaseapp.com",
        "databaseURL": "https://student-feedback-ce274.firebaseio.com",
        "projectId": "student-feedback-ce274",
        "storageBucket": "student-feedback-ce274.appspot.com",
        "messagingSenderId": "413664317933",
        "appId": "1:413664317933:web:371920131335cadb8057e4",
        "measurementId": "G-86L1FT3SFS"
    }
    return pyrebase.initialize_app(config)

import pyrebase


def ensure_user_db():
    # Firebase integration, no local user_db needed
    pass


def hash_password(password):
    # Not needed for Firebase
    return password

def authenticate(username, password):
    firebase = get_firebase()
    try:
        user = firebase.auth().sign_in_with_email_and_password(username, password)
        st.session_state.firebase_user = user
        # Persist token
        with open('auth_token.json', 'w') as f:
            json.dump(user, f)
        return True
    except Exception as e:
        return False

def register_user(username, email, password):
    firebase = get_firebase()
    try:
        user = firebase.auth().create_user_with_email_and_password(email, password)
        return True, "Account created successfully!"
    except Exception as e:
        msg = str(e)
        if 'EMAIL_EXISTS' in msg:
            return False, "Email already exists."
        return False, msg

def login_page():
    ensure_user_db()
    # Try to load persisted token and refresh if needed
    def refresh_id_token(user):
        import requests
        api_key = "AIzaSyAGkLBv-8IUkfarXeVJR8Wzj2YDMgBBXbI"
        refresh_token = user.get('refreshToken')
        if not refresh_token:
            return user
        url = f"https://securetoken.googleapis.com/v1/token?key={api_key}"
        payload = {
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token
        }
        try:
            resp = requests.post(url, data=payload)
            if resp.status_code == 200:
                data = resp.json()
                # Update user dict with new idToken and refreshToken
                user['idToken'] = data['id_token']
                user['refreshToken'] = data['refresh_token']
                user['email'] = user.get('email', '')
                user['localId'] = data.get('user_id', user.get('localId', ''))
                # Save updated token
                with open('auth_token.json', 'w') as f:
                    json.dump(user, f)
                # Update pyrebase token for session
                st.session_state.firebase_user = user
            return user
        except Exception:
            return user

    if not st.session_state.get('authenticated', False):
        if os.path.exists('auth_token.json'):
            try:
                with open('auth_token.json', 'r') as f:
                    user = json.load(f)
                # Always refresh token on load
                user = refresh_id_token(user)
                st.session_state.firebase_user = user
                st.session_state.authenticated = True
                st.session_state.username = user.get('email', '')
                # Only restore last tab if not already set
                if 'current_page' not in st.session_state or st.session_state.current_page == 'login':
                    last_tab = 'dashboard'
                    if os.path.exists('last_tab.json'):
                        try:
                            with open('last_tab.json', 'r') as tf:
                                last_tab = json.load(tf).get('current_page', 'dashboard')
                        except Exception:
                            last_tab = 'dashboard'
                    st.session_state.current_page = last_tab
            except Exception:
                st.session_state.authenticated = False
    st.markdown("""
    <style>
      
    body, .stApp {
        min-height: 100vh;
    }
    .main .block-container {
        max-width: 600px;
        margin: 0 auto;
        padding: 2rem 1rem;
    }
    .info-box {
        background: #fff;
        border-radius: 14px;
        box-shadow: 0 2px 12px rgba(74,107,255,0.08);
        border: 2px solid #e3f2fd;
        padding: 1.1rem 1.3rem 1.1rem 1.3rem;
        margin: 0 auto 1.5rem auto;
        text-align: center;
        font-family: 'Poppins', sans-serif;
    }
    .info-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #4a6bff;
        margin-bottom: 0.3rem;
    }
    .info-text {
        font-size: 0.98rem;
        color: #444;
        margin-bottom: 0.2rem;
    }
    .login-title {
        text-align: center;
        font-size: 1.5rem;
        font-weight: 700;
        margin-bottom: 1.3rem;
        color: #4a6bff;
        font-family: 'Poppins', sans-serif;
        letter-spacing: 0.5px;
    }
    .login-desc {
        text-align: center;
        font-size: 1rem;
        color: #666;
        margin-bottom: 1.2rem;
    }
    .stTextInput>div>div>input, .stTextInput>div>input {
        font-size: 1rem !important;
        padding: 0.45rem 0.8rem !important;
        border-radius: 7px !important;
        border: 1px solid #ced4da !important;
        background: #fff !important;
        color: #000 !important;  
    }
    .stButton>button {
        font-size: 1.05rem !important;
        padding: 0.5rem 1.3rem !important;
        border-radius: 7px !important;
        background: #4a6bff !important;
        color: white !important;
        border: none !important;
        margin-top: 0.8rem !important;
        box-shadow: 0 2px 8px rgba(74,107,255,0.08);
        transition: background 0.2s;
    }
    .stButton>button:hover {
        background: #3a56d4 !important;
    }
    .stTabs {
        padding: 0.5rem;
        border: 0.1px solid #808080;
        border-radius: 14px !important;
        overflow: hidden;
    }
    .stTabs [data-baseweb="tab"] {
        height: 44px;
        font-size: 17px;
        padding: 0 18px;
        text-align: center;
        color: #4a6bff;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background-color: #e3f2fd;
    }
    .stTabs [aria-selected="true"] {
        background-color: #e3f2fd;
        font-weight: bold;
        border-radius: var(--border-radius);
        color: #3a56d4;
    }
    .remember-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-top: 0.5rem;
        margin-bottom: 0.2rem;
    }
    # .show-password {
    #     font-size: 0.95rem;
    #     color: #4a6bff;
    #     cursor: pointer;
    #     margin-left: 0.5rem;
    # }
    /* Table Styling */
    .stDataFrame, .stTable {
        background: #fff !important;
        border-radius: 10px !important;
        border: 1px solid #e3f2fd !important;
        box-shadow: 0 2px 8px rgba(74,107,255,0.06);
        color: #333 !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # Info box above login
    st.markdown('''<div class="info-box">
        <div class="info-title">Welcome to Feedback Analysis System</div>
        <div class="info-text">Easily manage and analyze student feedback for your courses. Secure authentication, interactive dashboards, and detailed reports.</div>
        <div class="info-text">Login with your email and password.</div>
    </div>''', unsafe_allow_html=True)

    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])
    if st.session_state.get('signup_success', False):
        st.success("Account created successfully! Please log in with your new credentials.")
        st.session_state.signup_success = False
    with login_tab:
        st.markdown('<div class="login-title">Sign In</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-desc">Access your dashboard and manage feedback securely.</div>', unsafe_allow_html=True)
        with st.form("login_form"):
            username = st.text_input("Email", key="login_username")
            # show_pw = st.checkbox("Show password", key="show_pw_login")
            password = st.text_input("Password", type="password", key="login_password")            
            st.markdown('<div class="remember-row">', unsafe_allow_html=True)
            submitted = st.form_submit_button("Login")
            if submitted:
                if authenticate(username, password):
                    st.session_state.authenticated = True
                    st.session_state.current_page = 'dashboard'
                    st.session_state.username = username
                    st.success(f"Welcome, {username}!")
                    st.rerun()
                else:
                    st.error('Invalid username or password.')
    with signup_tab:
        st.markdown('<div class="login-title">Create Account</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-desc">Sign up to start sharing your feedback and accessing reports.</div>', unsafe_allow_html=True)
        with st.form("signup_form"):
            new_username = st.text_input("Choose a Username", key="new_username")
            new_email = st.text_input("Email Address", key="new_email")
            # show_pw_signup = st.checkbox("Show password", key="show_pw_signup")
            new_password = st.text_input("Create a Password", type="password" , key="new_password1")
            confirm_password = st.text_input("Confirm Password", type="password" , key="new_password2")
            signup_submitted = st.form_submit_button("Sign Up")
            if signup_submitted:
                if new_password != confirm_password:
                    st.error("Passwords do not match!")
                elif not new_username or not new_email or not new_password:
                    st.error("Please fill in all required fields.")
                else:
                    success, msg = register_user(new_username, new_email, new_password)
                    if success:
                        st.session_state.signup_success = True
                        st.info("You can now log in with your new credentials.")
                    else:
                        st.error(msg)
