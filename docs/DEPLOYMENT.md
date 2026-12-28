# Deployment and cost controls

This is a manual deployment checklist for the reference version. If the existing AWS lab works, keep it unchanged while preparing the public portfolio. Test this reference version separately or update deliberately after saving the original code. Never expose it publicly just to demonstrate the project.

1. Use the free-plan AWS project and its configured region (the original lab used Mumbai). Verify MFA and budget alert notifications. No paid plan upgrade or AWS Organizations is needed.
2. Create a general-purpose S3 bucket with an available unique name, block all public access, bucket-owner-enforced ownership and SSE-S3 encryption. Use only synthetic data. Create the `incoming/` prefix.
3. Create a DynamoDB Standard table named `SecurityEvents` with string partition key `event_id`, no sort key, on-demand capacity and AWS-owned encryption key.
4. Create a role trusted only by Lambda. Attach the AWS-managed `AWSLambdaBasicExecutionRole` policy for logging. Customize and attach the two inline templates in `iam/` for the actual table ARN and bucket prefix. Do not attach full-access storage policies. No long-lived access keys are required.
5. Create a Python 3.13 Lambda function named `SecurityEventAnalyzer` with the existing role. Paste the source code; handler `lambda_function.lambda_handler`. Set environment variables `SECURITY_EVENTS_TABLE=SecurityEvents` and `SECURITY_LOG_BUCKET=<your-bucket-name>`. Deploy. Start with 128 MB and a 10-second timeout. Keep any public function URL disabled. Do not attach a VPC just for this lab.
6. Add an S3 trigger for object-created events with prefix `incoming/` and suffix `.json`. Use the same region as the function, and verify the Lambda resource policy permits S3 invocation from your specific bucket and account. No files are written back to S3 by the function, avoiding a recursive upload loop.
7. Upload one sample JSON to the prefix and query DynamoDB for its event ID. Choose a fresh event ID when repeating a test. Reuse an ID intentionally to confirm duplicate prevention.
8. In CloudWatch Logs Insights select the function log group and use a short time range. Add a severity bar chart and recent alerts table from the queries in this repository. Add Lambda Invocations (Sum), Errors (Sum), and Duration (Average) metrics scoped to the function. Use manual refresh.
9. In CloudTrail Event history inspect your own management activity (for example CreateTable, RunInstances and TerminateInstances). Event history is regional and covers recent management events; it doesn't automatically display object or item data events. No CloudTrail Lake or new trail is needed for this exercise.
10. Before sharing screenshots or exporting log examples, redact account IDs, ARNs containing account IDs, principal/session IDs, IP addresses, access key IDs, tokens, request IDs, and credentials. Never publish raw audit exports.

## Verification and cleanup

- Confirm the intended test event in DynamoDB using `SELECT * FROM SecurityEvents WHERE event_id = 'EVT-103'` (replace ID as appropriate).
- Keep automatic dashboard refresh off; consider 7-day retention for training logs after saving redacted evidence.
- To retire only this lab, remove the S3 trigger first, then delete its Lambda function and log group, remove its dashboard, empty/delete the lab bucket, delete its table, and remove only its dedicated role/policies after confirming nothing else uses them. Deletion is permanent: export wanted evidence first.
- Confirm no EC2 instance or unused EBS volume from the EC2 lab remains. Review the credit balance and budget. Resources and queries can consume credits, and a budget notification is not a hard spending cap.
- If keeping the lab for a demo, keep it private, avoid frequent queries and remove it once finished. Save the repository before your free plan expires.

## AWS documentation

- [Lambda S3 trigger](https://docs.aws.amazon.com/lambda/latest/dg/with-s3.html)
- [DynamoDB conditional writes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html)
- [CloudWatch Logs Insights](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/AnalyzingLogData.html)
- [CloudTrail event history](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)
