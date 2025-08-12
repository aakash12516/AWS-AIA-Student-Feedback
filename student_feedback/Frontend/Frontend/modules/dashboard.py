import numpy as np
import plotly.express as px
import streamlit as st
import pandas as pd
from datetime import datetime
import boto3
from io import StringIO

def apply_theme():
    st.markdown("""
    <style>
    body, .stApp {
        min-height: 100vh;
    }
    .info-box {
        background: #fff;
        border-radius: 16px;
        box-shadow: 0 4px 18px rgba(74,107,255,0.10);
        border: 2.5px solid #d1e3ff;
        padding: 1.3rem 1.7rem 1.3rem 1.7rem;
        margin: 0 auto 2rem auto;
        text-align: center;
        font-family: 'Poppins', sans-serif;
    }
    .info-title {
        font-size: 1.18rem;
        font-weight: 700;
        color: #2a3a6b;
        margin-bottom: 0.35rem;
    }
    .info-text {
        font-size: 1.02rem;
        color: #3a56d4;
        margin-bottom: 0.25rem;
    }
    .stTabs {
        display: flex;
        border: none;
        border-radius: 0 !important;
        background: #fff;
        margin-bottom: 1.2rem;
        box-shadow: 0 2px 12px rgba(74,107,255,0.08);
        position: relative;
        height: 54px;
        align-items: center;
    }
    .stTabs [data-baseweb='tab'] {
        flex: 1;
        height: 54px;
        font-size: 18px;
        padding: 0 22px;
        text-align: center;
        color: #2a3a6b;
        font-weight: 600;
        background: none;
        border: none;
        position: relative;
        z-index: 1;
        transition: color 0.2s;
    }
    .stTabs [data-baseweb='tab']:hover {
        background-color: #e3f2fd;
        color: #4a6bff;
    }
    .stTabs [aria-selected='true'] {
        color: #4a6bff;
        font-weight: bold;
    }
    .stTabs .slide-indicator {
        position: absolute;
        bottom: 0;
        left: 0;
        height: 4px;
        width: 0;
        background: linear-gradient(90deg, #4a6bff 0%, #66bb6a 100%);
        border-radius: 2px;
        transition: left 0.3s, width 0.3s;
        z-index: 0;
    }
    .stButton>button {
        font-size: 1.05rem !important;
        padding: 0.5rem 1.3rem !important;
        border-radius: 7px !important;
        background: #3a56d4 !important;
        color: white !important;
        border: none !important;
        margin-top: 1rem !important;
        box-shadow: 0 4px 12px rgba(74,107,255,0.10);
        transition: background 0.2s;
    }
    .stButton>button:hover {
        background: #3a56d4 !important;
        color: #fff !important;
    }
    /* Table Styling */
    .stDataFrame, .stTable {
        background: #fff !important;
        border-radius: 12px !important;
        border: 2px solid #d1e3ff !important;
        box-shadow: 0 4px 14px rgba(74,107,255,0.09);
        color: #2a3a6b !important;
        font-size: 1.05rem !important;
    }
    .metric-card {
        background: #e3f2fd;
        border-radius: 12px;
        padding: 1.1rem 0.5rem;
        margin-bottom: 0.5rem;
        border: 2px solid #d1e3ff;
        text-align: center;
    }
    .metric-card .label {
        font-size: 3 rem;
        color: #2a3a6b;
        font-weight: 600;
    }
    .metric-card .value {
        font-size: 1.3rem;
        font-weight: 700;
    }
    .positive { color: #2ecc71; }
    .neutral { color: #f39c12; }
    .negative { color: #e74c3c; }
    
                
    .metric-card {
        background: lightgrey;
        border-radius: 12px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        margin: 0.5rem;
        border: 2px solid #d1e3ff;
    }
    .metric-card .label {
        font-size: 20px;
        font-weight: 600;
        color: #2a3a6b;
    }
    .metric-card .value {
        font-size: 1.7rem;
        font-weight: 700;
    }
    .total { color: blue;}
    .positive { color: green; }
    .neutral { color: #f39c12; }
    .negative { color: #e74c3c; }
    </style>
    """, unsafe_allow_html=True)

# ---------------- AWS CONFIG ----------------
AWS_REGION = "ap-south-1"
REPORTS_BUCKET = "sfa-feedback-reports"


# ---------------- S3 UTILITIES ----------------
def get_latest_report_key():
    """Fetch the latest report folder from S3 and return final_output_report.csv key."""
    s3 = boto3.client("s3", region_name=AWS_REGION)
    response = s3.list_objects_v2(Bucket=REPORTS_BUCKET, Prefix="reports/")
    
    if 'Contents' not in response:
        return None

    # Filter folders with final_output_report.csv
    report_files = [obj['Key'] for obj in response['Contents'] if obj['Key'].endswith("final_output_report.csv")]
    if not report_files:
        return None

    # Get the latest by LastModified
    all_files = response['Contents']
    all_files = [f for f in all_files if f['Key'].endswith("final_output_report.csv")]
    all_files.sort(key=lambda x: x['LastModified'], reverse=True)

    return all_files[0]['Key']


def download_report_csv(key):
    """Download latest report CSV as DataFrame."""
    s3 = boto3.client("s3", region_name=AWS_REGION)
    obj = s3.get_object(Bucket=REPORTS_BUCKET, Key=key)
    return pd.read_csv(obj['Body'])


# ---------------- DASHBOARD ----------------
def dashboard_page():
    apply_theme()
    st.title("📊 Feedback Sentiment Dashboard")

    # Fetch latest report
    latest_key = get_latest_report_key()
    if not latest_key:
        st.warning("⚠ No reports found in S3. Upload and process feedback first.")
        return

    st.info(f"📄 Showing latest report: **{latest_key}**")

    df = download_report_csv(latest_key)
    if df.empty:
        st.warning("⚠ The report CSV is empty.")
        return

    # Ensure timestamp column is datetime
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    else:
        df['timestamp'] = pd.Timestamp.now()

    # ---------------- SIDEBAR FILTERS ----------------
    with st.sidebar.expander("🔍 Filters", expanded=True):
        st.markdown("Apply filters to refine the dashboard.")

        sentiments = df['sentiment'].dropna().unique().tolist()
        selected_sentiments = st.multiselect("Select Sentiment", sentiments, default=[])

        courses = df['course'].dropna().unique().tolist() if 'course' in df.columns else []
        selected_courses = st.multiselect("Select Course", courses, default=[])

        departments = df['department'].dropna().unique().tolist() if 'department' in df.columns else []
        selected_departments = st.multiselect("Select Department", departments, default=[])


    # ---------------- APPLY FILTERS ----------------
    filtered_df = df.copy()

    if selected_sentiments:
        filtered_df = filtered_df[filtered_df['sentiment'].isin(selected_sentiments)]

    if selected_courses:
        filtered_df = filtered_df[filtered_df['course'].isin(selected_courses)]

    if selected_departments:
        filtered_df = filtered_df[filtered_df['department'].isin(selected_departments)]



    # ---------------- SUMMARY METRICS ----------------
    st.subheader("📌 Summary Metrics")
    col1, col2, col3, col4 = st.columns(4)

    total_count = len(filtered_df)
    pos_count = len(filtered_df[filtered_df['sentiment'] == 'Positive'])
    neu_count = len(filtered_df[filtered_df['sentiment'] == 'Neutral'])
    neg_count = len(filtered_df[filtered_df['sentiment'] == 'Negative'])

    with col1: st.markdown(f"<div class='metric-card'><div class='label'>Total Feedback</div><div class='value total'>{total_count}</div></div>", unsafe_allow_html=True)
    with col2: st.markdown(f"<div class='metric-card'><div class='label'>Positive</div><div class='value positive'>{pos_count}</div></div>", unsafe_allow_html=True)
    with col3: st.markdown(f"<div class='metric-card'><div class='label'>Neutral</div><div class='value neutral'>{neu_count}</div></div>", unsafe_allow_html=True)
    with col4: st.markdown(f"<div class='metric-card'><div class='label'>Negative</div><div class='value negative'>{neg_count}</div></div>", unsafe_allow_html=True)

    # ---------------- PIE CHART ----------------
    st.subheader("📊 Sentiment Distribution")
    if not filtered_df.empty:
        pie_data = filtered_df['sentiment'].value_counts().reset_index()
        pie_data.columns = ['sentiment', 'count']
        pie = px.pie(pie_data, names='sentiment', values='count',
                     color='sentiment',
                     color_discrete_map={'Positive': '#2ecc71', 'Neutral': '#f39c12', 'Negative': '#e74c3c'},
                     template='plotly_white')
        pie.update_traces(textinfo='percent+label', pull=[0.03] * len(pie_data))
        st.plotly_chart(pie, use_container_width=True)

    # ---------------- BAR CHART ----------------
    if not filtered_df.empty and 'course' in filtered_df.columns:
        st.subheader("📊 Sentiment by Course")
        bar_data = filtered_df.groupby(['course', 'sentiment']).size().reset_index(name='count')
        bar = px.bar(bar_data, x='course', y='count', color='sentiment', barmode='group',
                     color_discrete_map={'Positive': '#2ecc71', 'Neutral': '#f39c12', 'Negative': '#e74c3c'},
                     template='plotly_white')
        st.plotly_chart(bar, use_container_width=True)

    # ---------------- FILTERED TABLE ----------------
    st.subheader("📄 Filtered Feedback (Top 10)")
    display_cols = [c for c in ['timestamp', 'department', 'course', 'sentiment', 'feedback_text'] if c in filtered_df.columns]
    st.dataframe(filtered_df[display_cols].sort_values('timestamp', ascending=False).head(10),
                 use_container_width=True, hide_index=True)

    # ---------------- DOWNLOAD FILTERED CSV ----------------
    st.download_button(
        label='⬇ Download Filtered Data (CSV)',
        data=filtered_df.to_csv(index=False),
        file_name=f'filtered_feedback_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
        mime='text/csv'
    )
