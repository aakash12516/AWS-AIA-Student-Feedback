import uuid
from datetime import datetime, timezone
import boto3
from botocore.exceptions import ClientError
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from config import AWS_PROFILE, AWS_REGION, DDB_TABLE_UPLOADS

def get_session():
    if AWS_PROFILE:
        return boto3.session.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    return boto3.session.Session(region_name=AWS_REGION)

def put_upload_record(
    *,
    uploader: str,
    source_filename: str,
    s3_bucket: str,
    s3_key: str,
    file_sha256: str,
    file_size_bytes: int,
    record_extra: dict | None = None,
    table_name: str = DDB_TABLE_UPLOADS,
):
    session = get_session()
    ddb = session.resource("dynamodb")
    table = ddb.Table(table_name)

    upload_id = str(uuid.uuid4())
    upload_timestamp = datetime.now(timezone.utc).isoformat()

    item = {
        "upload_id": upload_id,
        "uploader": uploader,
        "upload_timestamp": upload_timestamp,
        "original_filename": source_filename,
        "s3_bucket": s3_bucket,
        "s3_key": s3_key,
        "file_sha256": file_sha256,
        "file_size_bytes": file_size_bytes,
    }
    if record_extra:
        item.update(record_extra)

    try:
        table.put_item(Item=item)
        return True, upload_id, None
    except ClientError as e:
        return False, None, str(e)
