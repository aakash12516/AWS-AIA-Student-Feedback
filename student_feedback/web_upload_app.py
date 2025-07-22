import io
import os
from datetime import datetime, timezone

from flask import (
    Flask, render_template, request, flash,
    redirect, url_for, send_file
)
from werkzeug.utils import secure_filename

from config import (
    S3_BUCKET_RAW,
    CLEANED_BUCKET,
    ALLOWED_EXTENSIONS,
    FILENAME_REGEX,
    DDB_TABLE_UPLOADS,
)
from S3_DDB_Feedback_upload.validators import is_allowed_extension, matches_naming_convention
from S3_DDB_Feedback_upload.ddb_utils import get_session
from S3_DDB_Feedback_upload.s3_utils import get_session as get_s3_session, generate_s3_key
from LAMBDA_Text_preprocessing.lambda_package.text_cleaner import clean_text  # we'll use row-by-row clean
import pandas as pd

app = Flask(__name__)
app.secret_key = "replace-with-secure-key"

# ------------------------------------------------------------------
# Upload raw file to S3
# ------------------------------------------------------------------
def upload_fileobj_to_s3(file_bytes, filename, uploader):
    session = get_s3_session()
    s3 = session.client("s3")

    s3_key = generate_s3_key(filename, uploader)
    metadata = {"uploader": uploader}

    try:
        s3.upload_fileobj(
            io.BytesIO(file_bytes),
            S3_BUCKET_RAW,
            s3_key,
            ExtraArgs={"Metadata": metadata, "ServerSideEncryption": "AES256"},
        )
        return True, s3_key, None
    except Exception as e:
        return False, None, str(e)

# ------------------------------------------------------------------
# Write uploader+timestamp to DynamoDB
# ------------------------------------------------------------------
def write_metadata_ddb_simple(upload_id, uploader, upload_timestamp):
    session = get_session()
    table = session.resource("dynamodb").Table(DDB_TABLE_UPLOADS)
    table.put_item(
        Item={
            "upload_id": upload_id,
            "uploader": uploader,
            "upload_timestamp": upload_timestamp,
        }
    )

# ------------------------------------------------------------------
# Clean uploaded file in memory & upload cleaned to CLEANED_BUCKET
# Returns (cleaned_bytes, cleaned_s3_key or None, error or None)
# ------------------------------------------------------------------
def clean_and_store(file_bytes, filename):
    """
    Reads CSV or JSON bytes, cleans feedback_text column, uploads cleaned
    CSV to CLEANED_BUCKET, and returns cleaned bytes for download.
    """
    # Detect extension
    is_json = filename.lower().endswith(".json")

    try:
        if is_json:
            # Read JSON into DataFrame; support list of objects
            df = pd.read_json(io.BytesIO(file_bytes))
        else:
            df = pd.read_csv(io.BytesIO(file_bytes))
    except Exception as e:
        return None, None, f"Failed to parse input file: {e}"

    if "feedback_text" not in df.columns:
        return None, None, "Input file missing 'feedback_text' column."

    # Clean
    df["feedback_text"] = df["feedback_text"].apply(clean_text)

    # Output to CSV (we standardize cleaned files as CSV)
    out_buf = io.StringIO()
    df.to_csv(out_buf, index=False)
    cleaned_bytes = out_buf.getvalue().encode("utf-8")

    # Upload cleaned to CLEANED_BUCKET
    session = get_s3_session()
    s3 = session.client("s3")
    cleaned_key = f"cleaned/{filename.rsplit('.',1)[0]}_cleaned.csv"

    try:
        s3.put_object(
            Bucket=CLEANED_BUCKET,
            Key=cleaned_key,
            Body=cleaned_bytes,
            ContentType="text/csv",
            ServerSideEncryption="AES256",
        )
    except Exception as e:
        return cleaned_bytes, None, f"Cleaned upload failed: {e}"

    return cleaned_bytes, cleaned_key, None

# ------------------------------------------------------------------
# Route
# ------------------------------------------------------------------
@app.route("/", methods=["GET", "POST"])
def upload_page():
    if request.method == "POST":
        uploader = request.form.get("uploader", "").strip()
        if not uploader:
            flash("Uploader name/ID is required.")
            return redirect(request.url)

        if "file" not in request.files:
            flash("No file part in request.")
            return redirect(request.url)

        file = request.files["file"]
        if file.filename == "":
            flash("No file selected.")
            return redirect(request.url)

        filename = secure_filename(file.filename)

        # Validate extension
        if not is_allowed_extension(filename):
            flash(f"Invalid extension. Allowed: {', '.join(ALLOWED_EXTENSIONS)}.")
            return redirect(request.url)

        # Validate naming pattern (strict)
        if not matches_naming_convention(filename):
            flash(f"Filename does not match required pattern: {FILENAME_REGEX}")
            return redirect(request.url)

        # Read file bytes
        file_bytes = file.read()

        # 1. Upload RAW to S3
        ok, s3_key, err = upload_fileobj_to_s3(file_bytes, filename, uploader)
        if not ok:
            flash(f"S3 upload failed: {err}")
            return redirect(request.url)

        # 2. Write metadata (uploader + timestamp) to DynamoDB
        timestamp = datetime.now(timezone.utc).isoformat()
        try:
            write_metadata_ddb_simple(s3_key, uploader, timestamp)
        except Exception as e:
            flash(f"WARNING: metadata write failed: {e}")

        # 3. Clean + store cleaned file + return download
        cleaned_bytes, cleaned_key, clean_err = clean_and_store(file_bytes, filename)
        if clean_err:
            flash(f"Cleaning issue: {clean_err}")
            # fallback: return to page with no cleaned download
            return redirect(url_for("upload_page"))

        flash(f"Uploaded raw file to S3 and cleaned file to s3://{CLEANED_BUCKET}/{cleaned_key}.")

        # Send cleaned CSV as an immediate download
        cleaned_filename = f"cleaned_{filename.rsplit('.',1)[0]}.csv"
        

    # GET
    return render_template("upload.html", pattern=FILENAME_REGEX)

if __name__ == "__main__":
    # Use host="0.0.0.0" if you need to access from another device on LAN
    app.run(debug=True)
