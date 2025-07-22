import os
import sys
import click
from datetime import datetime, timezone

from validators import validate_file
from s3_utils import upload_file
from ddb_utils import get_session
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from config import S3_BUCKET_RAW

from config import S3_BUCKET_RAW

@click.command()
@click.argument("filepath", type=click.Path(exists=True))
@click.option("--uploader", "-u", required=True, help="Name or ID of the person uploading.")
@click.option("--skip-name-check", is_flag=True, help="Skip strict filename regex check.")
@click.option("--no-ddb", is_flag=True, help="Do NOT write metadata to DynamoDB.")
def main(filepath, uploader, skip_name_check, no_ddb):
    print(f"Processing: {filepath}")

    # --- Validate file ---
    valid, messages = validate_file(
        filepath,
        enforce_name=not skip_name_check,
        check_csv=True
    )
    if not valid:
        print("Validation failed:")
        for msg in messages:
            print(f" - {msg}")
        sys.exit(1)
    print("Validation passed.")

    # --- Upload to S3 ---
    success, s3_key, err = upload_file(
        path=filepath,
        uploader=uploader,
        metadata={"uploader": uploader},
        tags={"uploader": uploader},
        bucket=S3_BUCKET_RAW
    )
    if not success:
        print(f"S3 upload failed: {err}")
        sys.exit(2)

    print(f"S3 upload complete: s3://{S3_BUCKET_RAW}/{s3_key}")

    # --- DynamoDB metadata (only uploader and timestamp) ---
    if no_ddb:
        print("Skipping DynamoDB metadata write (--no-ddb specified).")
        return

    try:
        session = get_session()
        ddb = session.resource("dynamodb")
        table = ddb.Table("sfa_feedback_uploads")  # Ensure this table exists

        upload_timestamp = datetime.now(timezone.utc).isoformat()
        response = table.put_item(
            Item={
                "upload_id": s3_key,          # Use S3 key as unique ID
                "uploader": uploader,
                "upload_timestamp": upload_timestamp
            }
        )
        print(f"Metadata written to DynamoDB: uploader={uploader}, timestamp={upload_timestamp}")
    except Exception as e:
        print(f"Failed to write metadata to DynamoDB: {e}")
        sys.exit(3)

    print("Done.")

if __name__ == "__main__":
    main()
