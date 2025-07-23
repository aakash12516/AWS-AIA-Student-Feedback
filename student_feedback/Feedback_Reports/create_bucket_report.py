import boto3
from config import (
    AWS_REGION,
    S3_BUCKET_OUTPUT,
)

def create_bucket(bucket_name, region):
    s3_resource = boto3.resource('s3', region_name=region)
    existing_buckets = [bucket.name for bucket in s3_resource.buckets.all()]
    
    if bucket_name not in existing_buckets:
        if region == 'us-east-1':
            s3_resource.create_bucket(Bucket=bucket_name)
        else:
            s3_resource.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={'LocationConstraint': region}
            )
        print(f"Created bucket: {bucket_name}")
    else:
        print(f"Bucket already exists: {bucket_name}")

create_bucket(S3_BUCKET_OUTPUT, AWS_REGION)