# Incident: S3 Bucket Access Denied (403 Forbidden)
**Severity:** Medium
**Symptoms:** User uploads failing; logs show `AccessDenied` for bucket `prod-assets-main`.
**Root Cause:** IAM role rotation or accidental change in Bucket Policy.
**Resolution Steps:**
1. Verify the IAM role attached to the EC2/Lambda.
2. Check the S3 Bucket Policy for `Allow` statements on `s3:PutObject`.
3. Ensure the `AWS_S3_BUCKET` environment variable is correct.
