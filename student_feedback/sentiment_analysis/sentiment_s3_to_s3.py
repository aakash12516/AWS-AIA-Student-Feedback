import os
import io
import pandas as pd
import boto3
import spacy
from textblob import TextBlob
from dotenv import load_dotenv


load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
S3_BUCKET_CLEANED = os.getenv("SFA_S3_BUCKET_CLEANED", "sfa-student-feedback-cleaned-data")
S3_PREFIX = "cleaned/"
ANNOTATED_BUCKET = "sfa-feedback-annotated"  # ✅ Target bucket for annotated output
S3_OUTPUT_KEY = "annotated/feedback_annotated.csv"


session = boto3.Session(region_name=AWS_REGION)
s3 = session.client("s3")


try:
    print(f"🔍 Looking for files in s3://{S3_BUCKET_CLEANED}/{S3_PREFIX}")
    response = s3.list_objects_v2(Bucket=S3_BUCKET_CLEANED, Prefix=S3_PREFIX)
    csv_files = [
        obj['Key'] for obj in response.get('Contents', [])
        if obj['Key'].endswith(".csv")
    ]

    if not csv_files:
        raise Exception("No CSV files found in the specified prefix.")

    latest_csv_key = sorted(csv_files, reverse=True)[0]
    print(f"✅ Found latest CSV: {latest_csv_key}")
except Exception as e:
    print(f"❌ Error finding CSV file: {e}")
    exit(1)


try:
    print(f"📥 Downloading {latest_csv_key} from s3://{S3_BUCKET_CLEANED}...")
    obj = s3.get_object(Bucket=S3_BUCKET_CLEANED, Key=latest_csv_key)
    df = pd.read_csv(io.BytesIO(obj["Body"].read()))
    print(f"✅ Loaded {len(df)} feedback entries.")
except Exception as e:
    print(f"❌ Error downloading or reading file: {e}")
    exit(1)


nlp = spacy.load("en_core_web_sm")

def analyze_sentiment(text):
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    if polarity > 0.1:
        return "Positive", polarity
    elif polarity < -0.1:
        return "Negative", polarity
    return "Neutral", polarity

def extract_keywords(text):
    doc = nlp(str(text))
    keywords = {ent.text for ent in doc.ents}
    if not keywords:
        keywords = {
            token.lemma_
            for token in doc
            if token.pos_ in {"NOUN", "PROPN", "ADJ"} and not token.is_stop
        }
    return ", ".join(keywords)

results = []
for _, row in df.iterrows():
    feedback = str(row.get("feedback_text", "")).strip()
    if not feedback:
        continue
    sentiment, score = analyze_sentiment(feedback)
    keywords = extract_keywords(feedback)
    results.append({
        "feedback_id": row.get("feedback_id", ""),
        "student_id": row.get("student_id", ""),
        "course": row.get("course", ""),
        "department": row.get("department", ""),
        "feedback_text": feedback,
        "sentiment": sentiment,
        "score": score,
        "keywords": keywords,
        "timestamp": row.get("timestamp", ""),
    })

out_df = pd.DataFrame(results)

try:
    existing_buckets = s3.list_buckets()["Buckets"]
    bucket_names = [b["Name"] for b in existing_buckets]

    if ANNOTATED_BUCKET not in bucket_names:
        print(f"🪣 Bucket '{ANNOTATED_BUCKET}' not found. Creating...")
        s3.create_bucket(
            Bucket=ANNOTATED_BUCKET,
            CreateBucketConfiguration={"LocationConstraint": AWS_REGION}
        )
        print(f"✅ Created bucket: {ANNOTATED_BUCKET}")
    else:
        print(f"🪣 Bucket '{ANNOTATED_BUCKET}' already exists. Using it.")
except Exception as e:
    print(f"❌ Bucket check/create failed: {e}")
    exit(1)


try:
    csv_buffer = io.StringIO()
    out_df.to_csv(csv_buffer, index=False)
    s3.put_object(Bucket=ANNOTATED_BUCKET, Key=S3_OUTPUT_KEY, Body=csv_buffer.getvalue().encode("utf-8"))
    print(f"✅ Uploaded annotated feedback to s3://{ANNOTATED_BUCKET}/{S3_OUTPUT_KEY}")
except Exception as e:
    print(f"❌ Upload failed: {e}")
