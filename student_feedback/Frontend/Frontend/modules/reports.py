import streamlit as st
import pandas as pd
import boto3
import plotly.express as px
from datetime import datetime
from io import BytesIO

AWS_REGION = "ap-south-1"
S3_BUCKET_REPORTS = "sfa-feedback-reports"

# ------------------------- STYLING -------------------------
def apply_theme():
    st.markdown("""
    <style>
    .info-box {
        background: #fff;
        border-radius: 16px;
        box-shadow: 0 4px 18px rgba(74,107,255,0.10);
        border: 2.5px solid #d1e3ff;
        padding: 1.3rem;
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
    </style>
    """, unsafe_allow_html=True)


# ------------------------- S3 UTILITIES -------------------------
def get_latest_report_folder():
    """Get the latest report folder from S3 based on timestamp."""
    s3 = boto3.client("s3", region_name=AWS_REGION)
    response = s3.list_objects_v2(Bucket=S3_BUCKET_REPORTS, Prefix="reports/", Delimiter="/")

    folders = [c['Prefix'] for c in response.get('CommonPrefixes', [])]
    if not folders:
        return None

    # Sort folders by timestamp (report_YYYY-MM-DD_HH-MM-SS)
    folders.sort(reverse=True)
    return folders[0]

def download_csv_from_s3(key):
    s3 = boto3.client("s3", region_name=AWS_REGION)
    obj = s3.get_object(Bucket=S3_BUCKET_REPORTS, Key=key)
    return pd.read_csv(obj['Body'])

def download_file_from_s3(key):
    s3 = boto3.client("s3", region_name=AWS_REGION)
    obj = s3.get_object(Bucket=S3_BUCKET_REPORTS, Key=key)
    return obj['Body'].read()

# ------------------------- Main Reports Page -------------------------
def view_reports_page():
    st.title("📊 Feedback Reports & Analytics")

    # Fetch the latest folder in reports bucket
    latest_folder = get_latest_report_folder()
    if not latest_folder:
        st.warning("⚠️ No reports found in S3 yet. Please upload feedback first.")
        return

    st.success(f"✅ Showing latest report: `{latest_folder}`")

    # Load core CSVs
    try:
        sentiment_summary = download_csv_from_s3(latest_folder + "sentiment_distribution.csv")
        keywords_summary = download_csv_from_s3(latest_folder + "top_keywords.csv")
        course_summary = download_csv_from_s3(latest_folder + "sentiment_summary_by_course.csv")
    except Exception as e:
        st.error(f"❌ Failed to load report files: {e}")
        return

    # ------------------------- Summary Metrics -------------------------
    st.subheader("Summary Metrics")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Feedback", int(sentiment_summary['count'].sum()))
    with col2:
        top_sentiment = sentiment_summary.sort_values('count', ascending=False).iloc[0]
        st.metric("Top Sentiment", f"{top_sentiment['sentiment']} ({int(top_sentiment['count'])})")

    # ------------------------- Sentiment Pie Chart -------------------------
    st.subheader("Sentiment Distribution")
    fig = px.pie(
        sentiment_summary,
        names='sentiment',
        values='count',
        color='sentiment',
        color_discrete_map={'Positive': 'green', 'Neutral': 'orange', 'Negative': 'red'}
    )
    fig.update_traces(textinfo='percent+label', pull=[0.03]*len(sentiment_summary))
    st.plotly_chart(fig, use_container_width=True)

    # ------------------------- Keywords Bar Chart -------------------------
    if not keywords_summary.empty:
        st.subheader("Top Keywords")
        fig2 = px.bar(
            keywords_summary,
            x='keyword',
            y='count',
            text='count',
            color='count',
            color_continuous_scale='Blues'
        )
        fig2.update_layout(xaxis_title="Keyword", yaxis_title="Frequency")
        st.plotly_chart(fig2, use_container_width=True)

    # ------------------------- Sentiment by Course -------------------------
    if not course_summary.empty:
        st.subheader("Sentiment Summary by Course")
        melted = course_summary.melt(id_vars='course', var_name='sentiment', value_name='count')
        fig3 = px.bar(
            melted,
            x='course',
            y='count',
            color='sentiment',
            barmode='group',
            color_discrete_map={'Positive': 'green', 'Neutral': 'orange', 'Negative': 'red'}
        )
        st.plotly_chart(fig3, use_container_width=True)

    # ------------------------- Download PDF Report -------------------------
    try:
        pdf_data = download_file_from_s3(latest_folder + "sentiment_summary.pdf")
        st.download_button(
            label="📥 Download Full PDF Report",
            data=pdf_data,
            file_name=f"sentiment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            mime="application/pdf"
        )
    except:
        st.warning("⚠️ PDF summary not found in S3.")

    try:
        csv_data = download_file_from_s3(latest_folder + "final_output_report.csv")
        st.download_button(
            label="📥 Download Full CSV Report",
            data=csv_data,
            file_name=f"sentiment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="application/csv"
        )
    except:
        st.warning("⚠️ CSV report not found in S3.")
