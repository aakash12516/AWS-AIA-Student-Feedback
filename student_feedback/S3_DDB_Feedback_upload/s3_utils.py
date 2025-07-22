import sys
import os
from datetime import datetime, timezone
import boto3
from botocore.exceptions import ClientError
from typing import Optional, Dict
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from config import AWS_PROFILE, AWS_REGION, S3_BUCKET_RAW

def get_session():
    if AWS_PROFILE:
        return boto3.session.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    return boto3.session.Session(region_name=AWS_REGION)

def _s3_client(session=None):
    session = session or get_session()
    return session.client("s3")

def generate_s3_key(original_filename: str, uploader: str, prefix: str = "uploads") -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_uploader = "".join(ch for ch in uploader if ch.isalnum() or ch in ("-", "_")).strip("_-")
    return f"{prefix}/{ts}_{safe_uploader}_{original_filename}"

def upload_file(
    path: str,
    uploader: str,
    metadata: Optional[Dict[str, str]] = None,
    tags: Optional[Dict[str, str]] = None,
    bucket: str = S3_BUCKET_RAW,
    s3_key: str | None = None,
    session=None,
) -> tuple[bool, str | None, str | None]:
    """
    Upload a local file to S3 with metadata and optional object tags.

    Returns (success, s3_key, error_message)
    """
    s3 = _s3_client(session)
    if s3_key is None:
        s3_key = generate_s3_key(os.path.basename(path), uploader)

    # Metadata keys must be lowercase and values strings
    meta = metadata or {}
    meta = {k.lower(): str(v) for k, v in meta.items()}

    extra_args = {
        "Metadata": meta,
        "ServerSideEncryption": "AES256",  # free SSE-S3 encryption
    }

    if tags:
        # Format: Key1=Value1&Key2=Value2...
        tag_str = "&".join(f"{k}={v}" for k, v in tags.items())
        extra_args["Tagging"] = tag_str

    try:
        s3.upload_file(path, bucket, s3_key, ExtraArgs=extra_args)
        return True, s3_key, None
    except ClientError as e:
        return False, None, str(e)
