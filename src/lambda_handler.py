"""AWS Lambda entry point.

Trigger: S3 "ObjectCreated" event on  s3://<bucket>/raw/  .
Every time a new orders CSV lands in raw/, this runs the ETL and writes the
processed tables to  s3://<bucket>/processed/  (which Athena + the dashboard read).
"""
import json
import urllib.parse

from src import etl


def lambda_handler(event, context):
    rec = event["Records"][0]["s3"]
    bucket = rec["bucket"]["name"]
    key = urllib.parse.unquote_plus(rec["object"]["key"])
    if not key.startswith("raw/") or not key.endswith(".csv"):
        return {"statusCode": 200, "body": "ignored"}

    result = etl.run(f"s3://{bucket}/{key}", f"s3://{bucket}/processed")
    return {"statusCode": 200, "body": json.dumps(result)}
