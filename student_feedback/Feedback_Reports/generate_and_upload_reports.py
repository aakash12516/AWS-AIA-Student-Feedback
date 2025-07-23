import os
import boto3
import pandas as pd
import matplotlib.pyplot as plt
from fpdf import FPDF
from io import StringIO, BytesIO
from datetime import datetime
import json

# === Configuration (Directly Defined) ===
AWS_REGION = "ap-south-1"
S3_BUCKET_ANNOTATED = "sfa-feedback-annotated"  # Annotated input
S3_BUCKET_OUTPUT = "sfa-feedback-reports"       # Output reports

# === Setup S3 Client ===
s3 = boto3.client('s3', region_name=AWS_REGION)

# === Helper: Get Latest File in Prefix ===
def get_latest_file(bucket_name, prefix):
    response = s3.list_objects_v2(Bucket=bucket_name, Prefix=prefix)
    files = response.get('Contents', [])
    if not files:
        raise FileNotFoundError(f"No files found at s3://{bucket_name}/{prefix}")
    latest = sorted(files, key=lambda x: x['LastModified'], reverse=True)[0]
    return latest['Key']

# === Timestamped Reports Path ===
RUN_ID = datetime.now().strftime("run_%Y-%m-%d_%H-%M-%S")
S3_REPORTS_PATH = f"reports/{RUN_ID}/"

# === 1. Load Latest Annotated File ===
ANNOTATED_PREFIX = "annotated/"
input_file_key = get_latest_file(S3_BUCKET_ANNOTATED, ANNOTATED_PREFIX)
print(f"📥 Latest input file: s3://{S3_BUCKET_ANNOTATED}/{input_file_key}")

response = s3.get_object(Bucket=S3_BUCKET_ANNOTATED, Key=input_file_key)
df = pd.read_csv(response['Body'])

# === 2. Clean keywords column ===
df['keywords'] = df['keywords'].apply(
    lambda x: [kw.strip() for kw in str(x).strip('"').split(',')] if pd.notnull(x) else []
)

# === 3. Sentiment Distribution ===
sentiment_counts = df['sentiment'].value_counts()
sentiment_percent = sentiment_counts / sentiment_counts.sum() * 100

sentiment_summary_df = pd.DataFrame({
    'sentiment': sentiment_counts.index,
    'count': sentiment_counts.values,
    'percentage': sentiment_percent.round(2)
})

# === 4. Top 10 Keywords ===
all_keywords = [kw for sublist in df['keywords'] for kw in sublist]
keywords_df = pd.Series(all_keywords).value_counts().head(10).reset_index()
keywords_df.columns = ['keyword', 'count']

# === 5. Sentiment by Course & Department ===
sentiment_by_course_df = df.groupby('course')['sentiment'].value_counts().unstack(fill_value=0).reset_index()
sentiment_by_dept_course_df = df.groupby(['department', 'course'])['sentiment'].value_counts().unstack(fill_value=0).reset_index()

# === 6. Final Output Report (Feedback-wise) ===
output_df = df[['feedback_id', 'sentiment', 'keywords', 'course', 'department']].copy()
output_df['keywords'] = output_df['keywords'].apply(lambda x: json.dumps(x))

# === 7. Pie Chart ===
colors = {'Positive': 'green', 'Neutral': 'orange', 'Negative': 'lightcoral'}
plt.figure(figsize=(6, 6))
sentiment_counts.plot(kind='pie', autopct='%1.1f%%', colors=[colors.get(i, 'gray') for i in sentiment_counts.index])
plt.ylabel('')
plt.title('Overall Sentiment Distribution')
buf_pie = BytesIO()
plt.tight_layout()
plt.savefig(buf_pie, format='png')
buf_pie.seek(0)
plt.close()

# === 8. Bar Chart ===
bar_df = df.groupby(['course', 'sentiment']).size().unstack().fillna(0)
bar_df = bar_df[list(colors.keys())]
bar_df.plot(kind='bar', figsize=(10, 5), color=[colors.get(c, 'gray') for c in bar_df.columns])
plt.title('Sentiment by Course')
plt.ylabel('Count')
plt.xticks(rotation=45)
plt.tight_layout()
buf_bar = BytesIO()
plt.savefig(buf_bar, format='png')
buf_bar.seek(0)
plt.close()

# === 9. PDF Report ===
pdf = FPDF()
pdf.add_page()
pdf.set_font("Arial", size=12)
pdf.cell(200, 10, txt="Sentiment Report Summary", ln=True, align='C')
pdf.ln(10)

pdf.cell(200, 10, txt="Overall Sentiment:", ln=True)
for s, p in sentiment_percent.items():
    pdf.cell(200, 10, txt=f"{s}: {p:.2f}%", ln=True)

pdf.ln(10)
pdf.cell(200, 10, txt="Top 10 Keywords:", ln=True)
for _, row in keywords_df.iterrows():
    pdf.cell(200, 10, txt=f"{row['keyword']}: {row['count']}", ln=True)

pdf_data = BytesIO(pdf.output(dest='S').encode('latin1'))

# === 10. Upload Helper ===
def upload_df(df, filename):
    csv_buf = StringIO()
    df.to_csv(csv_buf, index=False)
    s3.put_object(Bucket=S3_BUCKET_OUTPUT, Key=S3_REPORTS_PATH + filename, Body=csv_buf.getvalue())

# === 11. Upload All Reports ===
upload_df(sentiment_summary_df, "sentiment_distribution.csv")
upload_df(sentiment_by_course_df, "sentiment_by_course.csv")
upload_df(sentiment_by_dept_course_df, "sentiment_by_dept_course.csv")
upload_df(output_df, "final_output_report.csv")

s3.put_object(Bucket=S3_BUCKET_OUTPUT, Key=S3_REPORTS_PATH + "sentiment_pie_chart.png", Body=buf_pie.getvalue())
s3.put_object(Bucket=S3_BUCKET_OUTPUT, Key=S3_REPORTS_PATH + "sentiment_by_course_bar.png", Body=buf_bar.getvalue())
s3.put_object(Bucket=S3_BUCKET_OUTPUT, Key=S3_REPORTS_PATH + "sentiment_summary.pdf", Body=pdf_data.getvalue())

print(f"✅ Reports uploaded to: s3://{S3_BUCKET_OUTPUT}/{S3_REPORTS_PATH}")
