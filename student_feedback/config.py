import os
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

# Region (change if you configured another region)
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")

# Name your bucket; must be globally unique. Keep it lowercase, no spaces.
# You can override via env var.
S3_BUCKET_RAW = os.getenv("SFA_S3_BUCKET_RAW", "sfa-student-feedback-raw-input")

#Bucket to store cleaned files
S3_BUCKET_CLEANED = "sfa-student-feedback-cleaned-data"
CLEANED_BUCKET = os.getenv("SFA_CLEANED_BUCKET", "sfa-student-feedback-cleaned-data")

# Optional DynamoDB table for metadata
DDB_TABLE_UPLOADS = os.getenv("SFA_DDB_TABLE_UPLOADS", "sfa_feedback_uploads")

# Allowed upload extensions (Module 1 requirement: CSV or text). :contentReference[oaicite:12]{index=12}
ALLOWED_EXTENSIONS = {"csv","json"}

# Optional: enforce file naming like <institution>_<course>_<yyyymmdd>.csv
# You can tune this regex later.
FILENAME_REGEX = r"^[A-Za-z0-9]+_[A-Za-z0-9]+\.(csv|json)$"

# Default profile (leave None to use default)
AWS_PROFILE = os.getenv("AWS_PROFILE", None)
