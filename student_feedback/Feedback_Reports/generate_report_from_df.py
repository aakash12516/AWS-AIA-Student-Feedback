import boto3
import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from fpdf import FPDF
from io import StringIO, BytesIO
from datetime import datetime

AWS_REGION = "ap-south-1"
S3_BUCKET_REPORTS = "sfa-feedback-reports"

def generate_and_upload_reports(df: pd.DataFrame, original_filename: str):
    s3 = boto3.client("s3", region_name=AWS_REGION)
    s3_resource = boto3.resource("s3", region_name=AWS_REGION)

    # Create reports bucket if not exists
    if S3_BUCKET_REPORTS not in [b.name for b in s3_resource.buckets.all()]:
        s3.create_bucket(
            Bucket=S3_BUCKET_REPORTS,
            CreateBucketConfiguration={"LocationConstraint": AWS_REGION}
        )

    run_id = datetime.now().strftime("report_%Y-%m-%d_%H-%M-%S")
    s3_prefix = f"reports/{run_id}/"

    # Preprocess keywords
    df['keywords'] = df['keywords'].apply(
        lambda x: [kw.strip() for kw in str(x).strip('"').split(',')] if pd.notnull(x) else []
    )

    # ==================== Report 1: Sentiment Distribution ====================
    sentiment_counts = df['sentiment'].value_counts()
    sentiment_percent = sentiment_counts / sentiment_counts.sum() * 100

    sentiment_summary_df = pd.DataFrame({
        'sentiment': sentiment_counts.index,
        'count': sentiment_counts.values,
        'percentage': sentiment_percent.values.round(2)
    })

    # ==================== Report 2: Top Keywords ====================
    all_keywords = [kw for sublist in df['keywords'] for kw in sublist]
    keywords_df = pd.Series(all_keywords).value_counts().head(10).reset_index()
    keywords_df.columns = ['keyword', 'count']

    # ==================== Report 3: Sentiment by Course ====================
    sentiment_by_course_df = (
        df.groupby('course')['sentiment']
        .value_counts()
        .unstack(fill_value=0)
        .reset_index()
    )

    # ==================== Report 4: Sentiment by Dept & Course ====================
    sentiment_by_dept_course_df = (
        df.groupby(['department', 'course'])['sentiment']
        .value_counts()
        .unstack(fill_value=0)
        .reset_index()
    )

    # ==================== Save All CSVs to S3 ====================
    def upload_df(dataframe, filename):
        buf = StringIO()
        dataframe.to_csv(buf, index=False)
        s3.put_object(Bucket=S3_BUCKET_REPORTS, Key=s3_prefix + filename, Body=buf.getvalue())

    upload_df(sentiment_summary_df, "sentiment_distribution.csv")
    upload_df(keywords_df, "top_keywords.csv")
    upload_df(sentiment_by_course_df, "sentiment_summary_by_course.csv")
    upload_df(sentiment_by_dept_course_df, "sentiment_summary_by_dept_course.csv")

    # Only selected columns for final output
    final_columns = ['feedback_id', 'sentiment', 'keywords', 'course', 'department']
    upload_df(df[final_columns], "final_output_report.csv")
    
    # ==================== Charts ====================
    colors = {'Positive': 'green', 'Neutral': 'orange', 'Negative': 'red'}

    # Pie Chart
    plt.figure(figsize=(6, 6))
    sentiment_counts.plot(
        kind='pie',
        autopct='%1.1f%%',
        colors=[colors.get(i, 'gray') for i in sentiment_counts.index]
    )
    plt.title("Overall Sentiment Distribution")
    plt.ylabel('')
    buf_pie = BytesIO()
    plt.tight_layout()
    plt.savefig(buf_pie, format='png')
    buf_pie.seek(0)
    plt.close()

    # Bar Chart: Sentiment by Course
    grouped_bar = df.groupby(['course', 'sentiment']).size().unstack().fillna(0)
    available_sentiments = [s for s in colors if s in grouped_bar.columns]
    grouped_bar = grouped_bar[available_sentiments]

    fig, ax = plt.subplots(figsize=(10, 5))
    grouped_bar.plot(kind='bar', color=[colors[s] for s in available_sentiments], ax=ax)
    ax.set_title('Sentiment by Course')
    ax.set_xticklabels(ax.get_xticklabels(), rotation=45)
    fig.tight_layout()

    buf_bar = BytesIO()
    fig.savefig(buf_bar, format='png')
    buf_bar.seek(0)
    plt.close(fig)


    s3.put_object(Bucket=S3_BUCKET_REPORTS, Key=s3_prefix + 'sentiment_pie_chart.png', Body=buf_pie.getvalue())
    s3.put_object(Bucket=S3_BUCKET_REPORTS, Key=s3_prefix + 'sentiment_by_course_barchart.png', Body=buf_bar.getvalue())

    # ==================== PDF Summary ====================
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="Sentiment Report Summary", ln=True, align='C')
    pdf.ln(10)

    if not sentiment_percent.empty:
        pdf.cell(200, 10, txt="Sentiment Distribution:", ln=True)
        for s, p in sentiment_percent.items():
            pdf.cell(200, 10, txt=f"{s}: {p:.2f}%", ln=True)
        pdf.ln(5)

    if not keywords_df.empty:
        pdf.cell(200, 10, txt="Top Keywords:", ln=True)
        for _, row in keywords_df.iterrows():
            pdf.cell(200, 10, txt=f"{row['keyword']}: {row['count']}", ln=True)

    pdf_data = BytesIO(pdf.output(dest='S').encode('latin1'))
    s3.put_object(Bucket=S3_BUCKET_REPORTS, Key=s3_prefix + 'sentiment_summary.pdf', Body=pdf_data.getvalue())

    print(f"Uploaded reports to: s3://{S3_BUCKET_REPORTS}/{s3_prefix}")
