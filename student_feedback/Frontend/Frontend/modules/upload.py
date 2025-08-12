
import streamlit as st
import pandas as pd
import boto3
import io
import time
import json
from datetime import datetime

import sys, os
# Go two levels up to project root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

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
        font-size: 1.08rem !important;
        padding: 0.6rem 1.5rem !important;
        border-radius: 8px !important;
        background: #4a6bff !important;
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
    </style>
    """, unsafe_allow_html=True)

from S3_DDB_Feedback_upload.s3_utils import upload_file,get_session
from LAMBDA_Text_preprocessing.lambda_package.text_cleaner import clean_text
from sentiment_analysis.sentiment_utils import annotate_feedback
from Feedback_Reports.generate_report_from_df import generate_and_upload_reports

def upload_feedback_page():
    st.title("📤 Upload Feedback to AWS")
    st.subheader("Upload CSV File")

    uploader = st.text_input("Enter your name / ID:", key="uploader_input")
    uploaded_file = st.file_uploader("Choose a CSV file", type=['csv'])

    if st.button("Upload to S3 and Process"):
        # ---------- Step 0: Validation ----------
        if not uploader:
            st.error("Please enter your uploader name or ID.")
            return
        if not uploaded_file:
            st.error("Please select a CSV file to upload.")
            return

        filename = uploaded_file.name

        # ---------- Step 1: Upload RAW to S3 ----------
        file_bytes = uploaded_file.read()
        with st.spinner("📡 Uploading raw file to S3..."):
            success, raw_key, err = upload_file(
                file_data=file_bytes,                  # bytes from Streamlit uploader
                uploader=uploader,
                metadata={"filename": filename}        # metadata as dict
            )

            if not success:
                st.error(f"❌ Upload failed: {err}")
                return

            st.success(f"✅ File uploaded")

        # ---------- Step 2: Clean Data ----------
        with st.spinner("🧹 Cleaning feedback data..."):
            try:
                df = pd.read_csv(io.BytesIO(file_bytes))
                if "feedback_text" not in df.columns:
                    st.error("Missing 'feedback_text' column in CSV.")
                    return

                df["feedback_text"] = df["feedback_text"].apply(clean_text)

                # Save to Cleaned Bucket
                cleaned_key = f"cleaned/{filename.rsplit('.', 1)[0]}_cleaned.csv"
                cleaned_bytes = df.to_csv(index=False).encode("utf-8")
                session = get_session()
                s3 = session.client("s3", region_name="ap-south-1")
                s3.put_object(
                    Bucket="sfa-student-feedback-cleaned-data",
                    Key=cleaned_key,
                    Body=cleaned_bytes,
                    ContentType="text/csv",
                    ServerSideEncryption="AES256",
                )
                st.success(f"✅ Cleaned file uploaded")
            except Exception as e:
                st.error(f"❌ Cleaning failed: {e}")
                return

        # ---------- Step 3: Annotate Sentiments ----------
        with st.spinner("🔎 Annotating sentiments..."):
            try:
                annotated_df = annotate_feedback(df)
                annotated_key = f"annotated/{filename.rsplit('.', 1)[0]}_annotated.csv"
                annotated_bytes = annotated_df.to_csv(index=False).encode("utf-8")

                s3.put_object(
                    Bucket="sfa-feedback-annotated",
                    Key=annotated_key,
                    Body=annotated_bytes,
                    ContentType="text/csv",
                    ServerSideEncryption="AES256",
                )
                st.success(f"✅ Annotated file uploaded")
            except Exception as e:
                st.error(f"❌ Annotation failed: {e}")
                return

        # ---------- Step 4: Generate Reports ----------
        with st.spinner("📊 Generating reports..."):
            try:
                generate_and_upload_reports(annotated_df, filename)
                st.success("✅ Reports generated and uploaded successfully.")
            except Exception as e:
                st.error(f"❌ Report generation failed: {e}")
                return

        # ---------- Step 5: Redirect to Reports ----------
        st.session_state.current_page = "reports"
        st.rerun()
