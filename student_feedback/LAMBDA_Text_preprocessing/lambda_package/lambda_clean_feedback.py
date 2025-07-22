import os
import boto3
from text_cleaner import clean_feedback_csv
from config import CLEANED_BUCKET

s3 = boto3.client("s3")

def lambda_handler(event, context):
    for record in event["Records"]:
        src_bucket = record["s3"]["bucket"]["name"]
        src_key = record["s3"]["object"]["key"]
        filename = os.path.basename(src_key)

        # Temporary paths inside Lambda
        download_path = f"/tmp/{filename}"
        upload_path = f"/tmp/cleaned_{filename}"

        # Download file from RAW bucket
        s3.download_file(src_bucket, src_key, download_path)

        # Clean feedback
        clean_feedback_csv(download_path, upload_path)

        # Upload cleaned file to CLEANED_BUCKET
        cleaned_key = f"cleaned/{filename}"
        s3.upload_file(upload_path, CLEANED_BUCKET, cleaned_key)

        print(f"Cleaned file uploaded to s3://{CLEANED_BUCKET}/{cleaned_key}")
