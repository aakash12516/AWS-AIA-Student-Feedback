import boto3
from botocore.exceptions import ClientError
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from config import AWS_PROFILE, AWS_REGION, S3_BUCKET_CLEANED

def get_session():
    if AWS_PROFILE:
        return boto3.session.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    return boto3.session.Session(region_name=AWS_REGION)

def create_bucket(bucket_name, region):
    s3 = get_session().client("s3")

    # For 'us-east-1', no LocationConstraint is needed
    create_kwargs = {"Bucket": bucket_name}
    if region != "us-east-1":
        create_kwargs["CreateBucketConfiguration"] = {"LocationConstraint": region}

    try:
        s3.create_bucket(**create_kwargs)
        print(f"Bucket '{bucket_name}' created successfully in region {region}.")
    except ClientError as e:
        if e.response['Error']['Code'] == 'BucketAlreadyOwnedByYou':
            print(f"Bucket '{bucket_name}' already exists in your account.")
        elif e.response['Error']['Code'] == 'BucketAlreadyExists':
            print(f"Bucket name '{bucket_name}' is already taken globally. Use a unique name.")
        else:
            print(f"Error creating bucket: {e}")
            raise

if __name__ == "__main__":
    create_bucket(S3_BUCKET_CLEANED, AWS_REGION)
