import sys
import botocore
import boto3
from botocore.exceptions import ClientError
import os 
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from config import AWS_PROFILE, AWS_REGION, S3_BUCKET_RAW, DDB_TABLE_UPLOADS

def get_session():
    if AWS_PROFILE:
        return boto3.session.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    return boto3.session.Session(region_name=AWS_REGION)

def ensure_bucket(session, bucket_name, region):
    s3 = session.client("s3")
    try:
        s3.head_bucket(Bucket=bucket_name)
        print(f"S3 bucket '{bucket_name}' already exists (and you have access).")
        return
    except ClientError as e:
        error_code = int(e.response["Error"]["Code"])
        if error_code == 404:
            pass  # bucket not found; we'll create
        else:
            print(f"Unexpected error checking bucket: {e}")
            raise

    create_kwargs = {"Bucket": bucket_name}
    # us-east-1 is special; only include CreateBucketConfiguration if not that
    if region != "us-east-1":
        create_kwargs["CreateBucketConfiguration"] = {"LocationConstraint": region}

    try:
        s3.create_bucket(**create_kwargs)
        print(f"Created S3 bucket '{bucket_name}' in region {region}.")
    except ClientError as e:
        print(f"Failed to create bucket: {e}")
        sys.exit(1)

def ensure_ddb_table(session, table_name):
    ddb = session.client("dynamodb")
    existing = ddb.list_tables()["TableNames"]
    if table_name in existing:
        print(f"DynamoDB table '{table_name}' already exists.")
        return

    # Partition key: upload_id (string)
    # Sort key: upload_ts (string ISO8601) - allows range queries by time
    # You can adjust provisioned capacity; using on-demand (PAY_PER_REQUEST) keeps Free Tier friendly.
    try:
        resp = ddb.create_table(
            TableName=table_name,
            
            KeySchema=[
            {"AttributeName": "upload_id", "KeyType": "HASH"},
            {"AttributeName": "upload_timestamp", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
            {"AttributeName": "upload_id", "AttributeType": "S"},
            {"AttributeName": "upload_timestamp", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        print(f"Creating DynamoDB table '{table_name}'...")
        waiter = session.client("dynamodb").get_waiter("table_exists")
        waiter.wait(TableName=table_name)
        print("DynamoDB table is ready.")
    except ClientError as e:
        print(f"Failed to create DynamoDB table: {e}")
        sys.exit(1)

def main():
    session = get_session()
    ensure_bucket(session, S3_BUCKET_RAW, AWS_REGION)
    ensure_ddb_table(session, DDB_TABLE_UPLOADS)
    print("Infrastructure setup complete.")

if __name__ == "__main__":
    main()
