"""Training-only serverless security event analyzer; no live attack detection."""
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError

TABLE_NAME = os.environ.get("SECURITY_EVENTS_TABLE", "SecurityEvents")
ALLOWED_BUCKET = os.environ.get("SECURITY_LOG_BUCKET", "")
MAX_FILE_SIZE = 16 * 1024
PREFIX = "incoming/"
EVENT_ID = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)
s3 = boto3.client("s3")


def emit(result):
    # One structured log message per processed event; no raw file contents.
    print(json.dumps(result))
    return result


def analyze_event(event, source):
    if not isinstance(event, dict):
        return {"error": "Invalid event format"}
    attempts = event.get("failed_attempts")
    event_id = event.get("event_id")
    if type(attempts) is not int or not 0 <= attempts <= 1_000_000:
        return {"error": "Invalid failed_attempts value"}
    if not isinstance(event_id, str) or not EVENT_ID.fullmatch(event_id):
        return {"error": "Invalid event_id"}
    if attempts >= 10:
        severity, action = "HIGH", "Investigate potential brute force activity"
    elif attempts >= 5:
        severity, action = "MEDIUM", "Monitor authentication activity"
    else:
        severity, action = "LOW", "Continue monitoring"
    item = {
        "event_id": event_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "Failed Login Analysis",
        "failed_attempts": attempts,
        "severity": severity,
        "recommended_action": action,
        "status": "OPEN" if severity != "LOW" else "MONITORING",
        "source": source,
        "simulated": True,
    }
    try:
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(event_id)")
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return {"error": "Event ID already exists", "event_id": event_id}
        raise
    return {"message": "Security event saved successfully", "event": item}


def process_record(record):
    if not isinstance(record, dict) or record.get("eventSource") != "aws:s3":
        return {"error": "Invalid S3 event record"}
    try:
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])
    except (KeyError, TypeError, AttributeError):
        return {"error": "Invalid S3 event record"}
    if (not ALLOWED_BUCKET or bucket != ALLOWED_BUCKET
            or not key.startswith(PREFIX) or not key.endswith(".json")):
        return {"error": "Unauthorized file location"}
    response = s3.get_object(Bucket=bucket, Key=key)
    body = response["Body"]
    try:
        if response.get("ContentLength", 0) > MAX_FILE_SIZE:
            return {"error": "File too large"}
        raw = body.read(MAX_FILE_SIZE + 1)
    finally:
        body.close()
    if len(raw) > MAX_FILE_SIZE:
        return {"error": "File too large"}
    try:
        event = json.loads(raw)
    except (ValueError, UnicodeError):
        return {"error": "Invalid JSON file"}
    return analyze_event(event, "Amazon S3")


def lambda_handler(event, context):
    if not isinstance(event, dict):
        return emit({"error": "Invalid event format"})
    if event.get("Event") == "s3:TestEvent":
        return emit({"message": "S3 trigger verified"})
    if "Records" not in event:
        return emit(analyze_event(event, "Manual Test"))
    records = event["Records"]
    if not isinstance(records, list):
        return emit({"error": "Invalid S3 event records"})
    return {"results": [emit(process_record(record)) for record in records]}
