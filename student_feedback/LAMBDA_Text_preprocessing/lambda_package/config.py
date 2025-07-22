import os
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

# Region (change if you configured another region)
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")

# Name your bucket; must be globally unique. Keep it lowercase, no spaces.
# You can override via env var.

#Bucket to store cleaned files
S3_BUCKET_CLEANED = "sfa-student-feedback-cleaned-data"
CLEANED_BUCKET = os.getenv("SFA_CLEANED_BUCKET", "sfa-student-feedback-cleaned-data")

# Default profile (leave None to use default)
AWS_PROFILE = os.getenv("AWS_PROFILE", None)
