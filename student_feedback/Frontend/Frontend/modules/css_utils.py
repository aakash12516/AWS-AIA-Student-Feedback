import streamlit as st
import os

def load_css():
    css_path = os.path.join("assets", "style.css")
    if os.path.exists(css_path):
        with open(css_path) as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    # Enhanced CSS for navigation and layout
    st.markdown("""
    <style>
        /* Hide the Streamlit menu button */
        #MainMenu {visibility: hidden;}
        /* Hide the footer */
        footer {visibility: hidden;}
        /* Style the navigation bar */
        .stButton > button {
            width: 100%;
            margin: 0;
            transition: all 0.2s;
            border: 1px solid transparent;
        }
        .stButton > button:hover {
            background-color: #f0f2f6;
            border-color: #d9d9d9;
        }
        /* Style the active navigation button */
        .stButton > button[data-testid="baseButton-secondary"] {
            background-color: #4CAF50;
            color: white;
        }
        /* Style the logout button */
        #nav_logout > button {
            background-color: #f44336;
            color: white;
        }
        #nav_logout > button:hover {
            background-color: #d32f2f;
        }
        /* Ensure consistent button height */
        .stButton > button > div > p {
            margin: 0;
            padding: 0;
            font-size: 0.9rem;
        }
        /* Style the title */
        .stMarkdown h3 {
            margin: 0;
            padding: 0.5rem 0;
            color: #333;
        }
        /* Form styling */
        .stButton>button {
            border-radius: 4px;
            padding: 0.5rem 1rem;
            background-color: #4CAF50;
            color: white;
            border: none;
        }
        .stButton>button:hover {
            background-color: #45a049;
        }
        .stTextInput>div>div>input, .stTextArea>div>div>textarea {
            border-radius: 4px;
            border: 1px solid #ccc;
        }
        .stAlert {
            border-radius: 4px;
            padding: 1rem;
            margin-bottom: 1rem;
        }
        /* Remove extra padding around the main content */
        .block-container {
            padding-top: 1rem;
            padding-bottom: 1rem;
        }
        /* Adjust tab titles for better spacing */
        .stTabs [data-baseweb="tab"] {
            height: 50px;
            font-size: 18px;
            padding: 0 20px;
            text-align: center;
        }
        .stTabs [data-baseweb="tab"]:hover {
            background-color: #f0f2f6;
        }
        .stTabs [aria-selected="true"] {
            background-color: #e9ecef;
            font-weight: bold;
            border-radius: var(--border-radius);
        }
        /* Update title styling */
        .title {
            font-family: 'Poppins', sans-serif;
            font-size: 2.5rem;
            color: var(--primary-dark);
            text-align: center;
            margin-bottom: 1rem;
        }
    </style>
    """, unsafe_allow_html=True)
