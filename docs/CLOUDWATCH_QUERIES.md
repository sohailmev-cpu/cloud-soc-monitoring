# Monitoring queries

Select the Lambda log group `/aws/lambda/SecurityEventAnalyzer`. Use a short time range. Dashboard queries count log messages, not authoritative distinct incident records. With the reference code each result is logged separately.

## Recent alerts

```sql
fields @timestamp, @message
| filter @message like /Security event saved successfully/
| parse @message /"event_id"\s*:\s*"(?<alert_id>[^"]+)"/
| parse @message /"severity"\s*:\s*"(?<alert_severity>[^"]+)"/
| parse @message /"failed_attempts"\s*:\s*(?<attempts>\d+)/
| display @timestamp, alert_id, alert_severity, attempts
| sort @timestamp desc
| limit 20
```

## Severity chart

```sql
fields @message
| filter @message like /Security event saved successfully/
| parse @message /"severity"\s*:\s*"(?<alert_severity>HIGH|MEDIUM|LOW)"/
| filter ispresent(alert_severity)
| stats count(*) as events by alert_severity
| sort events desc
```

## Processing errors or validation rejections

```sql
fields @timestamp, @message
| filter @message like /ERROR/ or @message like /"error":/
| sort @timestamp desc
| limit 20
```

Add standard AWS/Lambda function metrics, scoped to the lab function: Invocations (Sum), Errors (Sum), Duration (Average). A returned validation error is not necessarily a Lambda runtime error.
